from sqlalchemy import Boolean, Computed, String, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..extensions import db
from .base import LINK_LENGTH, NAME_LENGTH, SoftDeleteMixin, TimestampMixin, active_value


class Channel(TimestampMixin, SoftDeleteMixin, db.Model):
    __tablename__ = "channels"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(NAME_LENGTH), nullable=False)
    channel_link: Mapped[str] = mapped_column(String(LINK_LENGTH), nullable=False)
    # Täglicher Import neuer Videos (importer.md); nur mit Link https://www.youtube.com/channel/<ID>
    auto_import: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )

    channel_link_active: Mapped[str | None] = mapped_column(
        String(LINK_LENGTH), Computed(active_value("channel_link"), persisted=True), unique=True
    )

    videos = relationship("Video", back_populates="channel")
