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


class ChannelInput(InputModel):
    name: Name
    channel_link: Url
