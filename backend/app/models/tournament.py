from datetime import date

from sqlalchemy import Computed, Date, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..extensions import db
from .base import LINK_LENGTH, NAME_LENGTH, SoftDeleteMixin, TimestampMixin, active_value, aliases_column


class Tournament(TimestampMixin, SoftDeleteMixin, db.Model):
    __tablename__ = "tournaments"
    __table_args__ = (
        UniqueConstraint("name_active", "start_date", name="uq_tournaments_name_start_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(NAME_LENGTH), nullable=False)
    city: Mapped[str] = mapped_column(String(NAME_LENGTH), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    jtr_link: Mapped[str | None] = mapped_column(String(LINK_LENGTH))
    aliases: Mapped[list[str]] = aliases_column()

    # Nur für die Eindeutigkeit unter nicht gelöschten Einträgen
    name_active: Mapped[str | None] = mapped_column(
        String(NAME_LENGTH), Computed(active_value("name"), persisted=True)
    )

    videos = relationship("Video", back_populates="tournament")
