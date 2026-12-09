from typing import Annotated

from pydantic import AfterValidator, EmailStr, Field

from ..models.user import EMAIL_LENGTH, LANGUAGES, USERNAME_LENGTH
from .common import InputModel


def _check_username(value: str) -> str:
    if "@" in value:
        raise ValueError("username must not contain @")
    return value


def _check_language(value: str) -> str:
    if value not in LANGUAGES:
        raise ValueError(f"language must be one of {', '.join(LANGUAGES)}")
    return value


Username = Annotated[
    str, Field(min_length=3, max_length=USERNAME_LENGTH), AfterValidator(_check_username)
]
Password = Annotated[str, Field(min_length=10)]
Language = Annotated[str, AfterValidator(_check_language)]


class NewUserInput(InputModel):
    """Regeln aus user-accounts.md: username min. 3 Zeichen ohne @, Passwort min. 10 Zeichen."""

    username: Username
    email: Annotated[EmailStr, Field(max_length=EMAIL_LENGTH)]
    password: Password
    language: Language
