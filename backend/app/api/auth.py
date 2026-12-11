"""Registrierung, E-Mail-Bestätigung, Login/Logout, Passwort zurücksetzen (user-accounts.md)."""

from flask import jsonify, make_response
from sqlalchemy import select

from ..auth import current_user, end_session, start_session
from ..errors import ApiError
from ..extensions import db
from ..mail import RESET_PASSWORD_PATH, VERIFY_EMAIL_PATH, link, send_template
from ..models import User, UserRoleEnum
from ..models.base import utcnow
from ..schemas import (
    EmailRequestInput,
    LoginInput,
    PasswordResetInput,
    RegisterInput,
    TokenInput,
    validate,
)
from ..tokens import hash_token
from ..users import (
    LOCK_DURATION,
    MAX_FAILED_LOGINS,
    hash_password,
    is_expired,
    json_body,
    password_matches,
    raise_if_taken,
    start_email_verification,
    start_password_reset,
    taken_fields,
)
from ..openapi import doc
from ..schemas.user import EmailRequestInput, LoginInput, PasswordResetInput, RegisterInput, TokenInput
from . import api
from .serializers import user_json

def invalid_token() -> ApiError:
    return ApiError(400, "invalid_token", "Link is invalid or expired", field="token")


def _send_verification(user: User, to: str, language: str) -> None:
    token = start_email_verification(user)
    db.session.commit()
    send_template("verify_email", to, language, user.username, link(VERIFY_EMAIL_PATH, token))


@api.post("/auth/register")
@doc("Anmeldung", json=RegisterInput, key=False)
def register():
    data = validate(RegisterInput, json_body())
    raise_if_taken(taken_fields(username=data.username, email=data.email))

    user = User(
        username=data.username,
        email=data.email,
        password_hash=hash_password(data.password),
        language=data.language,
        role=UserRoleEnum.USER,
    )
    db.session.add(user)
    _send_verification(user, user.email, data.language)
    return jsonify(status="verification_sent"), 201


@api.post("/auth/resend-verification")
@doc("Anmeldung", json=EmailRequestInput, key=False)
def resend_verification():
    """Immer dieselbe Antwort; Mail nur an unbestätigte, nicht gelöschte Accounts."""
    data = validate(EmailRequestInput, json_body())
    user = db.session.scalars(
        select(User).where(
            User.email == data.email,
            User.is_deleted.is_(False),
            User.email_verified_at.is_(None),
        )
    ).first()
    if user is not None:
        _send_verification(user, user.email, data.language)
    return jsonify(status="ok")


@api.post("/auth/verify-email")
@doc("Anmeldung", json=TokenInput, key=False)
def verify_email():
    """Bestätigt die Registrierung bzw. eine geänderte E-Mail-Adresse (pending_email)."""
    data = validate(TokenInput, json_body())
    user = db.session.scalars(
        select(User).where(
            User.email_verification_hash == hash_token(data.token), User.is_deleted.is_(False)
        )
    ).first()
    if user is None or is_expired(user.email_verification_expires_at):
        raise invalid_token()

    if user.email_verified_at is None:
        user.email_verified_at = utcnow()
    elif user.pending_email:
        raise_if_taken(taken_fields(email=user.pending_email, exclude=user))
        user.email = user.pending_email
        user.pending_email = None
    user.email_verification_hash = None
    user.email_verification_expires_at = None
    db.session.commit()
    return jsonify(status="ok")


@api.post("/auth/login")
@doc("Anmeldung", json=LoginInput, key=False)
def login():
    data = validate(LoginInput, json_body())
    field = User.email if "@" in data.login else User.username
    user = db.session.scalars(
        select(User).where(field == data.login, User.is_deleted.is_(False))
    ).first()
    if user is None:
        raise ApiError(401, "invalid_credentials", "Wrong username/email or password")

    now = utcnow()
    if user.locked_until is not None and user.locked_until > now:
        raise _locked(user)
    if user.email_verified_at is None:
        raise ApiError(403, "email_not_verified", "Email address is not confirmed yet")

    if not password_matches(user, data.password):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= MAX_FAILED_LOGINS:
            user.locked_until = now + LOCK_DURATION
            user.failed_login_attempts = 0  # nach Ablauf der Sperre wieder 5 Versuche
            db.session.commit()
            raise _locked(user)
        db.session.commit()
        raise ApiError(401, "invalid_credentials", "Wrong username/email or password")

    user.failed_login_attempts = 0
    user.locked_until = None
    response = make_response(jsonify(user=user_json(user)))
    start_session(user, response)
    return response


def _locked(user: User) -> ApiError:
    return ApiError(
        403, "account_locked", "Account is locked",
        locked_until=user.locked_until.isoformat() + "Z",
    )


@api.post("/auth/logout")
@doc("Anmeldung", key=False)
def logout():
    response = make_response("", 204)
    end_session(response)
    return response


@api.get("/auth/me")
@doc("Anmeldung")
def me():
    user = current_user()
    return jsonify(user=user_json(user) if user else None)


@api.post("/auth/password-reset")
@doc("Anmeldung", json=EmailRequestInput, key=False)
def request_password_reset():
    """Immer dieselbe Antwort; Mail nur an bestätigte, nicht gelöschte Accounts."""
    data = validate(EmailRequestInput, json_body())
    user = db.session.scalars(
        select(User).where(
            User.email == data.email,
            User.is_deleted.is_(False),
            User.email_verified_at.is_not(None),
        )
    ).first()
    if user is not None:
        token = start_password_reset(user)
        db.session.commit()
        send_template(
            "reset_password", user.email, data.language, user.username,
            link(RESET_PASSWORD_PATH, token),
        )
    return jsonify(status="ok")


@api.post("/auth/password-reset/confirm")
@doc("Anmeldung", json=PasswordResetInput, key=False)
def confirm_password_reset():
    data = validate(PasswordResetInput, json_body())
    user = db.session.scalars(
        select(User).where(
            User.password_reset_hash == hash_token(data.token), User.is_deleted.is_(False)
        )
    ).first()
    if user is None or is_expired(user.password_reset_expires_at):
        raise invalid_token()

    user.password_hash = hash_password(data.password)
    user.password_reset_hash = None
    user.password_reset_expires_at = None
    db.session.commit()
    return jsonify(status="ok")
