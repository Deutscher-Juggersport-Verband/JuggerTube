"""Session-Authentifizierung und Rechteprüfung nach Rolle."""

from datetime import timedelta
from functools import wraps

from flask import current_app, g, request
from sqlalchemy import delete, select

from .errors import ApiError
from .extensions import db
from .models import ApiKey, User, UserRoleEnum, UserSession
from .models.base import utcnow
from .tokens import hash_token, new_token


def load_current_user() -> None:
    """before_request: g.user aus dem API-Key (Header ``Authorization: Bearer <key>``) oder dem
    Session-Cookie laden (None für Gäste). Ein Request mit Key hat die Rechte des Besitzers;
    ein ungültiger oder widerrufener Key führt zu 401 (kein Rückfall auf die Session)."""
    g.user = None
    g.session = None
    g.api_key = None
    header = request.headers.get("Authorization", "")
    if header[:7].lower() == "bearer ":
        load_api_key(header[7:].strip())
        return
    token = request.cookies.get(current_app.config["SESSION_COOKIE_NAME"])
    if not token:
        return
    user_session = db.session.scalars(
        select(UserSession).where(UserSession.token_hash == hash_token(token))
    ).first()
    if user_session is None or user_session.expires_at <= utcnow():
        return
    user = user_session.user
    if user.is_deleted or user.email_verified_at is None:
        return
    g.user = user
    g.session = user_session


def load_api_key(key: str) -> None:
    api_key = db.session.scalars(select(ApiKey).where(ApiKey.key_hash == hash_token(key))).first()
    if (
        api_key is None
        or api_key.revoked_at is not None
        or api_key.user.is_deleted
        or api_key.user.email_verified_at is None
    ):
        raise ApiError(401, "invalid_api_key", "Invalid or revoked API key")
    api_key.last_used_at = utcnow()
    db.session.commit()
    g.user = api_key.user
    g.api_key = api_key


def current_api_key() -> ApiKey | None:
    return g.get("api_key")


def current_user() -> User | None:
    return g.get("user")


def start_session(user: User, response) -> None:
    lifetime = timedelta(days=current_app.config["SESSION_LIFETIME_DAYS"])
    token, token_hash = new_token()
    db.session.execute(delete(UserSession).where(UserSession.expires_at <= utcnow()))
    db.session.add(UserSession(token_hash=token_hash, user=user, expires_at=utcnow() + lifetime))
    db.session.commit()
    response.set_cookie(
        current_app.config["SESSION_COOKIE_NAME"],
        token,
        max_age=int(lifetime.total_seconds()),
        httponly=True,
        secure=current_app.config["SESSION_COOKIE_SECURE"],
        samesite="Lax",
        path="/",
    )


def end_session(response) -> None:
    if g.get("session") is not None:
        db.session.delete(g.session)
        db.session.commit()
    clear_cookie(response)


def end_all_sessions(user: User) -> None:
    db.session.execute(delete(UserSession).where(UserSession.user_id == user.id))


def clear_cookie(response) -> None:
    response.delete_cookie(current_app.config["SESSION_COOKIE_NAME"], path="/")


ROLE_LEVEL = {UserRoleEnum.USER: 1, UserRoleEnum.MODERATOR: 2, UserRoleEnum.ADMIN: 3}


def has_role(user: User | None, minimum: str) -> bool:
    """True, wenn user mindestens die Rolle minimum ('user', 'moderator', 'admin') hat."""
    return user is not None and ROLE_LEVEL[user.role] >= ROLE_LEVEL[UserRoleEnum(minimum)]


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if current_user() is None:
            raise ApiError(401, "not_authenticated", "Login required")
        return view(*args, **kwargs)

    return wrapper


def roles_required(*roles: UserRoleEnum):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = current_user()
            if user is None:
                raise ApiError(401, "not_authenticated", "Login required")
            if user.role not in roles:
                raise ApiError(403, "forbidden", "Insufficient role")
            return view(*args, **kwargs)

        return wrapper

    return decorator


moderator_required = roles_required(UserRoleEnum.MODERATOR, UserRoleEnum.ADMIN)
admin_required = roles_required(UserRoleEnum.ADMIN)
