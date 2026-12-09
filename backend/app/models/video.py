from datetime import date, datetime

from sqlalchemy import Computed, Date, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..extensions import db
from .base import (
    LINK_LENGTH,
    NAME_LENGTH,
    SoftDeleteMixin,
    TimestampMixin,
    active_value,
    enum_column,
)
from .enums import GameSystemTypesEnum, VideoCategoriesEnum, VideoStatusEnum, WeaponTypesEnum


class Video(TimestampMixin, SoftDeleteMixin, db.Model):
    __tablename__ = "videos"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(NAME_LENGTH), nullable=False)
    category: Mapped[VideoCategoriesEnum] = mapped_column(
        enum_column(VideoCategoriesEnum), nullable=False
    )
    video_link: Mapped[str] = mapped_column(String(LINK_LENGTH), nullable=False)
    upload_date: Mapped[date] = mapped_column(Date, nullable=False)
    date_of_recording: Mapped[date | None] = mapped_column(Date)
    comment: Mapped[str | None] = mapped_column(Text)
    game_system: Mapped[GameSystemTypesEnum | None] = mapped_column(
        enum_column(GameSystemTypesEnum)
    )
    weapon_type: Mapped[WeaponTypesEnum | None] = mapped_column(enum_column(WeaponTypesEnum))
    topic: Mapped[str | None] = mapped_column(String(NAME_LENGTH))
    guests: Mapped[str | None] = mapped_column(Text)
    status: Mapped[VideoStatusEnum] = mapped_column(enum_column(VideoStatusEnum), nullable=False)

    uploader_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    channel_id: Mapped[int] = mapped_column(ForeignKey("channels.id"), nullable=False)
    tournament_id: Mapped[int | None] = mapped_column(ForeignKey("tournaments.id"))
    team_one_id: Mapped[int | None] = mapped_column(ForeignKey("teams.id"))
    team_two_id: Mapped[int | None] = mapped_column(ForeignKey("teams.id"))
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime)

    video_link_active: Mapped[str | None] = mapped_column(
        String(LINK_LENGTH), Computed(active_value("video_link"), persisted=True), unique=True
    )

    uploader = relationship("User", foreign_keys=[uploader_id])
    reviewed_by = relationship("User", foreign_keys=[reviewed_by_id])
    channel = relationship("Channel", back_populates="videos")
    tournament = relationship("Tournament", back_populates="videos")
    team_one = relationship("Team", foreign_keys=[team_one_id])
    team_two = relationship("Team", foreign_keys=[team_two_id])
