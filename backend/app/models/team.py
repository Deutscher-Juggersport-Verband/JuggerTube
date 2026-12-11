from sqlalchemy import Computed, String
from sqlalchemy.orm import Mapped, mapped_column

from ..extensions import db
from .base import NAME_LENGTH, SoftDeleteMixin, TimestampMixin, active_value, aliases_column


class Team(TimestampMixin, SoftDeleteMixin, db.Model):
    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(NAME_LENGTH), nullable=False)
    city: Mapped[str | None] = mapped_column(String(NAME_LENGTH))
    aliases: Mapped[list[str]] = aliases_column()

    name_active: Mapped[str | None] = mapped_column(
        String(NAME_LENGTH), Computed(active_value("name"), persisted=True), unique=True
    )
