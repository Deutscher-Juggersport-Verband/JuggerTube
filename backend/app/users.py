"""Gemeinsame Logik für Accounts (API und CLI)."""

from datetime import datetime, timedelta

from flask import request
from sqlalchemy import func, or_, select
from werkzeug.security import check_password_hash, generate_password_hash

from .errors import ApiError
from .extensions import db
from .models import User, UserRoleEnum
from .models.base import utcnow
from .schemas import ValidationFailed
from .tokens import new_token

VERIFICATION_VALIDITY = timedelta(hours=24)
RESET_VALIDITY = timedelta(hours=1)
MAX_FAILED_LOGINS = 5
LOCK_DURATION = timedelta(hours=2)
UNVERIFIED_RETENTION = timedelta(days=5)


def hash_password(password: str) -> str:
    return generate_password_hash(password)


def password_matches(user: User, password: str) -> bool:
    return check_password_hash(user.password_hash, password)


def taken_fields(username: str | None = None, email: str | None = None,
                 exclude: User | None = None) -> list[str]:
    """Belegte username/email; gelöschte Accounts zählen mit (user-accounts.md)."""
    conditions = []
    if username is not None:
        conditions.append(User.username == username)
    if email is not None:
        conditions.append(User.email == email)
    if not conditions:
        return []
    query = select(User).where(or_(*conditions))
    if exclude is not None:
        query = query.where(User.id != exclude.id)
    users = db.session.scalars(query).all()
    fields = []
    if username is not None and any(u.username == username for u in users):
        fields.append("username")
    if email is not None and any(u.email == email for u in users):
        fields.append("email")
    return fields


def raise_if_taken(fields: list[str]) -> None:
    if fields:
        raise ApiError.many(
            409, [{"code": "taken", "field": f, "message": f"{f} is already taken"} for f in fields]
        )


def start_email_verification(user: User) -> str:
    """Neues Bestätigungs-Token (ein altes wird damit ungültig)."""
    token, token_hash = new_token()
    user.email_verification_hash = token_hash
    user.email_verification_expires_at = utcnow() + VERIFICATION_VALIDITY
    return token


def start_password_reset(user: User) -> str:
    token, token_hash = new_token()
    user.password_reset_hash = token_hash
    user.password_reset_expires_at = utcnow() + RESET_VALIDITY
    return token


def is_expired(moment: datetime | None) -> bool:
    return moment is None or moment <= utcnow()


def active_admin_count() -> int:
    return db.session.scalar(
        select(func.count()).select_from(User).where(
            User.role == UserRoleEnum.ADMIN, User.is_deleted.is_(False)
        )
    )


def wrong_password(field: str = "current_password") -> ValidationFailed:
    return ValidationFailed(
        [{"field": field, "code": "wrong_password", "message": "Password is incorrect"}]
    )


def json_body() -> dict:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}
