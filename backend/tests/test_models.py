from datetime import datetime, timedelta

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import (
    ApiKey,
    Team,
    Tournament,
    VideoCategoriesEnum,
    VideoStatusEnum,
    uniqueness_conflicts,
)

from .factories import make_channel, make_team, make_tournament, make_user, make_video


def test_all_tables_exist_after_migration():
    tables = set(inspect(db.engine).get_table_names())
    assert {"tournaments", "teams", "channels", "videos", "users", "api_keys"} <= tables


def test_timestamps_and_soft_delete_defaults():
    team = make_team()
    db.session.commit()

    assert team.is_deleted is False
    assert team.created_at is not None
    assert team.updated_at is not None


def test_updated_at_changes_on_update():
    team = make_team()
    past = datetime(2020, 1, 1)
    team.created_at = past
    team.updated_at = past
    db.session.commit()

    team.city = "Hamburg"
    db.session.commit()

    assert team.created_at == past
    assert team.updated_at > past + timedelta(days=1)


def test_enums_are_stored_as_lowercase_values():
    make_video(category=VideoCategoriesEnum.SPARBUILDING, status=VideoStatusEnum.APPROVED)
    db.session.commit()

    row = db.session.execute(text("SELECT category, status FROM videos")).one()
    assert tuple(row) == ("sparbuilding", "approved")


def test_user_defaults():
    user = make_user()
    db.session.commit()

    assert user.role.value == "user"
    assert user.failed_login_attempts == 0
    assert user.is_deleted is False


def test_api_key_has_no_soft_delete_or_updated_at():
    columns = {c.name for c in ApiKey.__table__.columns}
    assert "is_deleted" not in columns
    assert "updated_at" not in columns
    assert {"user_id", "name", "key_hash", "auto_approve", "last_used_at", "revoked_at",
            "created_at"} <= columns


def test_api_key_defaults():
    key = ApiKey(user=make_user(), name="Scraper", key_hash="hash")
    db.session.add(key)
    db.session.commit()

    assert key.auto_approve is False
    assert key.created_at is not None
    assert key.revoked_at is None


# --- Eindeutigkeit -----------------------------------------------------------


@pytest.mark.parametrize(
    "make, value",
    [
        (lambda **kw: make_team(**kw), {"name": "Pink Pain"}),
        (lambda **kw: make_channel(**kw), {"channel_link": "https://youtube.com/@x"}),
        (lambda **kw: make_video(**kw), {"video_link": "https://youtu.be/x"}),
        (lambda **kw: make_tournament(**kw), {"name": "DM", "start_date": datetime(2025, 6, 1).date()}),
    ],
    ids=["team", "channel", "video", "tournament"],
)
def test_unique_among_not_deleted_entries(make, value):
    first = make(**value)
    db.session.commit()

    with pytest.raises(IntegrityError):
        make(**value)
    db.session.rollback()

    first = db.session.get(type(first), first.id)
    first.is_deleted = True
    db.session.commit()

    second = make(**value)  # gelöschte Einträge zählen nicht
    db.session.commit()
    assert second.id != first.id


def test_tournament_same_name_with_other_start_date_is_allowed():
    make_tournament(name="DM", start_date=datetime(2024, 6, 1).date())
    make_tournament(name="DM", start_date=datetime(2025, 6, 1).date())
    db.session.commit()
    assert db.session.query(Tournament).count() == 2


@pytest.mark.parametrize("field", ["username", "email"])
def test_user_unique_even_if_deleted(field):
    value = "taken" if field == "username" else "taken@example.org"
    make_user(**{field: value}, is_deleted=True)
    db.session.commit()

    with pytest.raises(IntegrityError):
        make_user(**{field: value})
    db.session.rollback()


def test_uniqueness_conflicts_ignores_deleted_entries_except_users():
    deleted_team = make_team(name="Rigor Mortis", is_deleted=True)
    make_user(username="anna", email="anna@example.org", is_deleted=True)
    db.session.commit()

    from app.models import User

    assert uniqueness_conflicts(Team(name="Rigor Mortis")) == []
    assert uniqueness_conflicts(User(username="anna", email="new@example.org")) == ["username"]

    make_team(name="Rigor Mortis")
    db.session.commit()
    # Wiederherstellen des gelöschten Teams wäre jetzt ein Konflikt
    assert uniqueness_conflicts(deleted_team) == ["name"]


def test_uniqueness_conflicts_for_tournament_uses_name_and_start_date():
    existing = make_tournament(name="DM", start_date=datetime(2025, 6, 1).date())
    db.session.commit()

    assert uniqueness_conflicts(existing) == []  # sich selbst nicht mitzählen
    assert uniqueness_conflicts(
        Tournament(name="DM", start_date=datetime(2025, 6, 1).date())
    ) == ["name", "start_date"]
    assert uniqueness_conflicts(Tournament(name="DM", start_date=datetime(2026, 6, 1).date())) == []
