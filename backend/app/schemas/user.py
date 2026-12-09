from typing import Annotated

from pydantic import AfterValidator, EmailStr, Field, ValidationInfo, field_validator

from ..models.user import EMAIL_LENGTH, LANGUAGES, USERNAME_LENGTH
from .common import InputModel, Name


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
Email = Annotated[EmailStr, Field(max_length=EMAIL_LENGTH)]
Password = Annotated[str, Field(min_length=10)]
AnyPassword = Annotated[str, Field(min_length=1)]
Language = Annotated[str, AfterValidator(_check_language)]


def _confirm_matches(source: str):
    def check(value: str, info: ValidationInfo) -> str:
        if source in info.data and value != info.data[source]:
            raise ValueError("passwords do not match")
        return value

    return check


class NewUserInput(InputModel):
    """Regeln aus user-accounts.md: username min. 3 Zeichen ohne @, Passwort min. 10 Zeichen."""

    username: Username
    email: Email
    password: Password
    language: Language


class RegisterInput(NewUserInput):
    password_confirm: str

    _confirm = field_validator("password_confirm")(_confirm_matches("password"))


class LoginInput(InputModel):
    login: Annotated[str, Field(min_length=1)]  # username oder email
    password: AnyPassword


class EmailRequestInput(InputModel):
    """Passwort zurücksetzen / Bestätigungsmail erneut senden."""

    email: Email
    language: Language


class TokenInput(InputModel):
    token: Annotated[str, Field(min_length=1)]


class PasswordResetInput(TokenInput):
    password: Password
    password_confirm: str

    _confirm = field_validator("password_confirm")(_confirm_matches("password"))


class AccountUpdateInput(InputModel):
    """Teil-Update: nur gesendete Felder werden geändert."""

    name: Name | None = None
    username: Username | None = None
    language: Language | None = None


class EmailChangeInput(InputModel):
    email: Email
    current_password: AnyPassword


class PasswordChangeInput(InputModel):
    current_password: AnyPassword
    new_password: Password
    new_password_confirm: str

    _confirm = field_validator("new_password_confirm")(_confirm_matches("new_password"))


class CurrentPasswordInput(InputModel):
    current_password: AnyPassword
