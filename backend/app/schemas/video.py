"""Validierung von Videos nach Kategorie (siehe datenmodell.md, Validierung nach Kategorie).

- Fehlt ein Pflichtfeld der Kategorie -> ValidationFailed mit code "missing" pro Feld (API: HTTP 400).
- Felder, die für die Kategorie nicht erlaubt sind, werden ignoriert und als None gespeichert.
- Kategoriewechsel: validate_video_update() prüft die zusammengeführten Werte; apply_video_data()
  schreibt alle Felder, nicht mehr erlaubte Felder werden dadurch geleert.
"""

from datetime import date
from typing import Any

from pydantic import PositiveInt

from ..models import (
    GameSystemTypesEnum,
    Video,
    VideoCategoriesEnum as Cat,
    WeaponTypesEnum,
)
from .common import InputModel, Name, OptionalText, Url, ValidationFailed, empty_to_none, validate

CONDITIONAL_FIELDS = (
    "game_system",
    "weapon_type",
    "topic",
    "tournament_id",
    "team_one_id",
    "team_two_id",
)

# Kategorie -> (Pflichtfelder, optionale Felder) unter den bedingten Feldern
CATEGORY_RULES: dict[Cat, tuple[set[str], set[str]]] = {
    Cat.MATCH: ({"game_system", "tournament_id", "team_one_id", "team_two_id"}, set()),
    Cat.ANALYSIS: (set(), set()),
    Cat.AWARDS: (set(), {"tournament_id"}),
    Cat.HIGHLIGHTS: (set(), {"tournament_id"}),
    Cat.REPORTS: ({"topic"}, set()),
    Cat.SPARBUILDING: ({"weapon_type"}, set()),
    Cat.OTHER: (set(), {"tournament_id"}),
    Cat.PODCAST: (set(), set()),
    Cat.SONG: (set(), set()),
    Cat.TRAINING: (set(), set()),
}


def required_fields(category: Cat) -> set[str]:
    return CATEGORY_RULES[category][0]


def allowed_fields(category: Cat) -> set[str]:
    required, optional = CATEGORY_RULES[category]
    return required | optional


class VideoInput(InputModel):
    name: Name
    category: Cat
    video_link: Url
    upload_date: date
    date_of_recording: date | None = None
    comment: OptionalText | None = None
    game_system: GameSystemTypesEnum | None = None
    weapon_type: WeaponTypesEnum | None = None
    topic: Name | None = None
    guests: OptionalText | None = None
    channel_id: PositiveInt
    tournament_id: PositiveInt | None = None
    team_one_id: PositiveInt | None = None
    team_two_id: PositiveInt | None = None


VIDEO_FIELDS = tuple(VideoInput.model_fields)


def _parse_category(value: Any) -> Cat | None:
    if isinstance(value, Cat):
        return value
    try:
        return Cat(value)
    except ValueError:
        return None


def validate_video(data: dict[str, Any]) -> VideoInput:
    data = empty_to_none(dict(data))
    category = _parse_category(data.get("category"))

    if category is not None:
        for field in CONDITIONAL_FIELDS:
            if field not in allowed_fields(category):
                data[field] = None  # nicht erlaubt -> ignorieren

    errors: list[dict[str, str]] = []
    video: VideoInput | None = None
    try:
        video = validate(VideoInput, data)
    except ValidationFailed as exc:
        errors.extend(exc.errors)

    if category is not None:
        fields_with_errors = {e["field"] for e in errors}
        for field in sorted(required_fields(category)):
            if data.get(field) is None and field not in fields_with_errors:
                errors.append(
                    {
                        "field": field,
                        "code": "missing",
                        "message": f"Field required for category {category.value}",
                    }
                )

    if video is not None and video.team_one_id and video.team_one_id == video.team_two_id:
        errors.append(
            {
                "field": "team_two_id",
                "code": "same_team",
                "message": "team_two_id must differ from team_one_id",
            }
        )

    if errors:
        raise ValidationFailed(errors)
    assert video is not None
    return video


def video_to_data(video: Video) -> dict[str, Any]:
    return {field: getattr(video, field) for field in VIDEO_FIELDS}


def validate_video_update(video: Video, changes: dict[str, Any]) -> VideoInput:
    """Änderungen auf ein bestehendes Video anwenden und das Ergebnis validieren."""
    return validate_video({**video_to_data(video), **changes})


def apply_video_data(video: Video, data: VideoInput) -> Video:
    """Alle validierten Felder setzen; nicht erlaubte Felder sind None und werden geleert."""
    for field in VIDEO_FIELDS:
        setattr(video, field, getattr(data, field))
    return video
