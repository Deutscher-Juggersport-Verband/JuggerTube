"""Modelle nur für die OpenAPI-Dokumentation (Abfrageparameter, Importformat, Antworten).

Die eigentliche Validierung läuft über die Eingabeschemas bzw. in den Routen.
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from ..models import GameSystemTypesEnum, UserRoleEnum, VideoCategoriesEnum, WeaponTypesEnum
from .entities import ChannelInput, TeamInput, TournamentInput


class ErrorItem(BaseModel):
    code: str
    message: str
    field: str | None = None


class ErrorResponse(BaseModel):
    errors: list[ErrorItem]


class PageQuery(BaseModel):
    page: int = Field(1, ge=1, description="Seite (20 Einträge pro Seite)")


class EntityListQuery(PageQuery):
    q: str | None = Field(None, description="Teilstring im Namen (Turniere/Teams auch in den Aliasen)")
    aliases: bool = Field(True, description="Bei Turnieren/Teams auch die Aliase durchsuchen")


class VideoListQuery(PageQuery):
    name: str | None = Field(None, description="Teilstring im Videotitel")
    team: str | None = Field(None, description="Teilstring im Namen von Team 1 oder Team 2")
    tournament: str | None = Field(None, description="Teilstring im Turniernamen")
    category: VideoCategoriesEnum | None = None
    channel_id: int | None = None
    team_id: int | None = Field(None, description="ID von Team 1 oder Team 2")
    tournament_id: int | None = None
    sort: Literal["created_desc", "name_asc", "name_desc", "recorded_desc", "recorded_asc",
                  "uploaded_desc"] = "created_desc"


class ReviewQuery(PageQuery):
    status: Literal["pending", "declined"]


class RoleBody(BaseModel):
    role: UserRoleEnum


class TournamentRef(BaseModel):
    name: str
    start_date: date


class ImportVideo(BaseModel):
    """Wie ein einzelnes Video, Verweise aber über eindeutige Merkmale statt IDs."""

    name: str
    category: VideoCategoriesEnum
    video_link: str
    upload_date: date
    date_of_recording: date | None = None
    comment: str | None = None
    game_system: GameSystemTypesEnum | None = None
    weapon_type: WeaponTypesEnum | None = None
    topic: str | None = None
    guests: str | None = None
    channel_link: str = Field(description="channel_link eines Kanals")
    tournament: TournamentRef | None = Field(None, description="name + start_date eines Turniers")
    team_one: str | None = Field(None, description="name eines Teams")
    team_two: str | None = Field(None, description="name eines Teams")


class ImportBody(BaseModel):
    """Insgesamt maximal 500 Einträge; Verarbeitung: Kanäle, Teams, Turniere, Videos."""

    channels: list[ChannelInput] = []
    teams: list[TeamInput] = []
    tournaments: list[TournamentInput] = []
    videos: list[ImportVideo] = []


class ImportEntryResult(BaseModel):
    index: int = Field(description="Position in der Liste des Requests")
    result: Literal["created", "skipped", "error"]
    id: int | None = Field(None, description="bei created und skipped (bestehender Eintrag)")
    errors: list[ErrorItem] | None = None


class ImportResponse(BaseModel):
    channels: list[ImportEntryResult]
    teams: list[ImportEntryResult]
    tournaments: list[ImportEntryResult]
    videos: list[ImportEntryResult]
    summary: dict[str, int]


class ApiKeyCreated(BaseModel):
    key: str = Field(description="Wird nur bei der Erzeugung angezeigt")
