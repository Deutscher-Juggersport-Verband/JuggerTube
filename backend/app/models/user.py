from datetime import datetime

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..extensions import db
from .base import NAME_LENGTH, SoftDeleteMixin, TimestampMixin, enum_column
from .enums import UserRoleEnum

USERNAME_LENGTH = 64
EMAIL_LENGTH = 254
HASH_LENGTH = 255
LANGUAGES = ("de", "en")
DEFAULT_LANGUAGE = "en"


class User(TimestampMixin, SoftDeleteMixin, db.Model):
    """Eindeutigkeit von username/email gilt auch für gelöschte Accounts (normale Unique-Indizes)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(USERNAME_LENGTH), nullable=False, unique=True)
    email: Mapped[str] = mapped_column(String(EMAIL_LENGTH), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(HASH_LENGTH), nullable=False)
    password_reset_hash: Mapped[str | None] = mapped_column(String(HASH_LENGTH), index=True)
    name: Mapped[str | None] = mapped_column(String(NAME_LENGTH))
    picture: Mapped[str | None] = mapped_column(String(NAME_LENGTH))
    role: Mapped[UserRoleEnum] = mapped_column(
        enum_column(UserRoleEnum), nullable=False, default=UserRoleEnum.USER
    )
    language: Mapped[str] = mapped_column(String(2), nullable=False)
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime)
    email_verification_expires_at: Mapped[datetime | None] = mapped_column(DateTime)
    email_verification_hash: Mapped[str | None] = mapped_column(String(HASH_LENGTH), index=True)
    pending_email: Mapped[str | None] = mapped_column(String(EMAIL_LENGTH))
    password_reset_expires_at: Mapped[datetime | None] = mapped_column(DateTime)
    failed_login_attempts: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    locked_until: Mapped[datetime | None] = mapped_column(DateTime)

    api_keys = relationship("ApiKey", back_populates="user")
