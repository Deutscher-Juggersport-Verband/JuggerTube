import pytest

from app.models import (
    GameSystemTypesEnum,
    VideoCategoriesEnum,
    WeaponTypesEnum,
)
from app.schemas import (
    ChannelInput,
    TeamInput,
    TournamentInput,
    ValidationFailed,
    apply_video_data,
    validate,
    validate_video,
    validate_video_update,
)

from .factories import make_team, make_tournament, make_video, match_data

BASE = {
    "name": "Video",
    "video_link": "https://www.youtube.com/watch?v=abc",
    "upload_date": "2025-01-01",
    "channel_id": 1,
}


def missing(data) -> list[str]:
    with pytest.raises(ValidationFailed) as exc:
        validate_video(data)
    return sorted(exc.value.missing_fields)


@pytest.mark.parametrize(
    "category, required",
    [
        ("match", ["game_system", "team_one_id", "team_two_id", "tournament_id"]),
        ("reports", ["topic"]),
        ("sparbuilding", ["weapon_type"]),
    ],
)
def test_category_required_fields(category, required):
    assert missing({**BASE, "category": category}) == required


@pytest.mark.parametrize(
    "category", ["analysis", "awards", "highlights", "other", "podcast", "song", "training"]
)
def test_categories_without_additional_required_fields(category):
    video = validate_video({**BASE, "category": category})
    assert video.category == VideoCategoriesEnum(category)


def test_general_required_fields():
    assert missing({}) == ["category", "channel_id", "name", "upload_date", "video_link"]


def test_valid_match(app):
    video = validate_video(match_data())
    assert video.game_system is GameSystemTypesEnum.STONES


def test_empty_strings_count_as_missing():
    assert missing({**BASE, "category": "reports", "topic": "  "}) == ["topic"]


@pytest.mark.parametrize(
    "category, kept",
    [
        ("awards", {"tournament_id"}),
        ("highlights", {"tournament_id"}),
        ("other", {"tournament_id"}),
        ("analysis", set()),
        ("reports", {"topic"}),
        ("sparbuilding", {"weapon_type"}),
        ("training", set()),
    ],
)
def test_fields_not_allowed_for_category_are_ignored(category, kept):
    data = {
        **BASE,
        "category": category,
        "game_system": "stones",
        "weapon_type": "qtip",
        "topic": "Thema",
        "tournament_id": 3,
        "team_one_id": 4,
        "team_two_id": 5,
    }
    video = validate_video(data)
    conditional = ["game_system", "weapon_type", "topic", "tournament_id", "team_one_id",
                   "team_two_id"]
    for field in conditional:
        if field in kept:
            assert getattr(video, field) is not None, field
        else:
            assert getattr(video, field) is None, field


def test_invalid_value_in_not_allowed_field_is_ignored():
    video = validate_video({**BASE, "category": "song", "weapon_type": "unbekannt"})
    assert video.weapon_type is None


def test_tournament_optional_for_awards():
    assert validate_video({**BASE, "category": "awards"}).tournament_id is None


def test_teams_must_differ(app):
    data = match_data()
    data["team_two_id"] = data["team_one_id"]
    with pytest.raises(ValidationFailed) as exc:
        validate_video(data)
    assert [e["field"] for e in exc.value.errors] == ["team_two_id"]


def test_invalid_enum_and_url():
    with pytest.raises(ValidationFailed) as exc:
        validate_video({**BASE, "category": "sparbuilding", "weapon_type": "axe",
                        "video_link": "kein-link"})
    assert {e["field"] for e in exc.value.errors} == {"weapon_type", "video_link"}


def test_unknown_fields_are_ignored():
    video = validate_video({**BASE, "category": "song", "status": "approved", "foo": 1})
    assert not hasattr(video, "foo")
    assert not hasattr(video, "status")


def test_category_change_clears_fields_no_longer_allowed(app):
    video = make_video(
        category=VideoCategoriesEnum.MATCH,
        game_system=GameSystemTypesEnum.SETS,
        tournament=make_tournament(),
        team_one=make_team(),
        team_two=make_team(),
    )

    data = validate_video_update(video, {"category": "sparbuilding", "weapon_type": "staff"})
    apply_video_data(video, data)

    assert video.category is VideoCategoriesEnum.SPARBUILDING
    assert video.weapon_type is WeaponTypesEnum.STAFF
    for field in ["game_system", "tournament_id", "team_one_id", "team_two_id"]:
        assert getattr(video, field) is None


def test_category_change_requires_new_fields(app):
    video = make_video(category=VideoCategoriesEnum.SONG)
    with pytest.raises(ValidationFailed) as exc:
        validate_video_update(video, {"category": "reports"})
    assert exc.value.missing_fields == ["topic"]


def test_tournament_validation():
    data = {"name": "DM", "city": "Berlin", "start_date": "2025-06-14", "end_date": "2025-06-14"}
    assert validate(TournamentInput, data).end_date.isoformat() == "2025-06-14"

    with pytest.raises(ValidationFailed) as exc:
        validate(TournamentInput, {**data, "end_date": "2025-06-13"})
    assert exc.value.errors[0]["field"] == "end_date"

    with pytest.raises(ValidationFailed) as exc:
        validate(TournamentInput, {"jtr_link": "nope"})
    assert sorted(exc.value.missing_fields) == ["city", "end_date", "name", "start_date"]


def test_team_and_channel_validation():
    assert validate(TeamInput, {"name": " Pink Pain "}).name == "Pink Pain"
    assert validate(TeamInput, {"name": "X", "city": ""}).city is None
    with pytest.raises(ValidationFailed):
        validate(ChannelInput, {"name": "Kanal", "channel_link": "nicht gültig"})


def test_errors_contain_context_for_frontend_texts():
    from app.schemas import TeamInput

    with pytest.raises(ValidationFailed) as exc:
        validate(TeamInput, {"name": "x" * 300})
    assert exc.value.errors[0]["code"] == "string_too_long"
    assert exc.value.errors[0]["ctx"] == {"max_length": 255}
