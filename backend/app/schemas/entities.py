from datetime import date

from pydantic import ValidationInfo, field_validator

from .common import InputModel, Name, Url


class TournamentInput(InputModel):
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


class TeamInput(InputModel):
    name: Name
    city: Name | None = None


class ChannelInput(InputModel):
    name: Name
    channel_link: Url
