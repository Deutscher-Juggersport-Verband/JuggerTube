from typing import Annotated, Any

from pydantic import AfterValidator, BaseModel, ConfigDict, HttpUrl, StringConstraints, TypeAdapter
from pydantic import ValidationError as PydanticValidationError

from ..models.base import LINK_LENGTH, NAME_LENGTH

_url_adapter = TypeAdapter(HttpUrl)


def _check_url(value: str) -> str:
    _url_adapter.validate_python(value)
    return value  # Originalwert speichern (HttpUrl würde ihn normalisieren)


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=NAME_LENGTH)]
OptionalText = Annotated[str, StringConstraints(strip_whitespace=True)]
Url = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=LINK_LENGTH),
    AfterValidator(_check_url),
]


class InputModel(BaseModel):
    """Basis für Eingabeschemas: unbekannte Felder werden ignoriert."""

    model_config = ConfigDict(extra="ignore")


class ValidationFailed(Exception):
    """Validierung fehlgeschlagen; errors = Liste von {field, code, message}."""

    def __init__(self, errors: list[dict[str, str]]):
        super().__init__(errors)
        self.errors = errors

    @property
    def missing_fields(self) -> list[str]:
        return [e["field"] for e in self.errors if e["code"] == "missing"]


def empty_to_none(data: dict[str, Any]) -> dict[str, Any]:
    """Leere Strings aus Formularen wie fehlende Werte behandeln."""
    return {k: (None if isinstance(v, str) and v.strip() == "" else v) for k, v in data.items()}


def convert_errors(exc: PydanticValidationError) -> list[dict[str, str]]:
    return [
        {
            "field": ".".join(str(part) for part in err["loc"]) or "__all__",
            "code": err["type"],
            "message": err["msg"],
        }
        for err in exc.errors()
    ]


def validate(model: type[BaseModel], data: dict[str, Any]):
    try:
        return model.model_validate(empty_to_none(data))
    except PydanticValidationError as exc:
        raise ValidationFailed(convert_errors(exc)) from exc
