import re
from datetime import date

from pydantic import ValidationInfo, field_validator, model_validator

from .common import Alias, InputModel, Name, Url


class AliasesMixin(InputModel):
    """Aliase (datenmodell.md): Duplikate und ein Alias gleich dem eigenen Namen werden entfernt."""

    aliases: list[Alias] = []

    @field_validator("aliases", mode="before")
    @classmethod
    def none_is_empty(cls, value):
        return [] if value is None else value

    @model_validator(mode="after")
    def clean_aliases(self):
        seen: set[str] = set()
        cleaned = []
        for alias in self.aliases:
            if alias != self.name and alias not in seen:
                seen.add(alias)
                cleaned.append(alias)
        self.aliases = cleaned
        return self


class TournamentInput(AliasesMixin):
    name: Name
    city: Name
    start_date: date
    end_date: date
    jtr_link: Url | None = None

    @field_validator("end_date")
    @classmethod
    def end_not_before_start(cls, value: date, info: ValidationInfo) -> date:
        start = info.data.get("start_date")
        if start is not None and value < start:
            raise ValueError("end_date must not be before start_date")
        return value


class TeamInput(AliasesMixin):
    name: Name
    city: Name | None = None


# Form, die der YouTube-Importer anlegt und über die er Videos zuordnet (importer.md)
YOUTUBE_CHANNEL_LINK = re.compile(r"^https://www\.youtube\.com/channel/(UC[A-Za-z0-9_-]{22})$")


def youtube_channel_id(link: str) -> str | None:
    """Kanal-ID aus einem Link https://www.youtube.com/channel/<ID>, sonst None."""
    match = YOUTUBE_CHANNEL_LINK.match(link or "")
    return match.group(1) if match else None


class ChannelInput(InputModel):
    name: Name
    channel_link: Url
    auto_import: bool = False

    @field_validator("auto_import", mode="before")
    @classmethod
    def none_is_false(cls, value):
        return False if value is None else value

    @field_validator("auto_import")
    @classmethod
    def needs_channel_id_link(cls, value: bool, info: ValidationInfo) -> bool:
        link = info.data.get("channel_link")
        if value and link is not None and youtube_channel_id(link) is None:
            raise ValueError("auto_import needs a channel link https://www.youtube.com/channel/<channel id>")
        return value
