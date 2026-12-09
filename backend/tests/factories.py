from datetime import date
from itertools import count

from app.extensions import db
from app.models import (
    Channel,
    GameSystemTypesEnum,
    Team,
    Tournament,
    User,
    UserRoleEnum,
    Video,
    VideoCategoriesEnum,
    VideoStatusEnum,
)

_seq = count(1)


def add(obj):
    db.session.add(obj)
    db.session.flush()
    return obj


def make_team(**kw) -> Team:
    return add(Team(**{"name": f"Team {next(_seq)}", **kw}))


def make_tournament(**kw) -> Tournament:
    defaults = {
        "name": f"Turnier {next(_seq)}",
        "city": "Berlin",
        "start_date": date(2025, 6, 14),
        "end_date": date(2025, 6, 15),
    }
    return add(Tournament(**{**defaults, **kw}))


def make_channel(**kw) -> Channel:
    n = next(_seq)
    return add(Channel(**{"name": f"Kanal {n}", "channel_link": f"https://youtube.com/@k{n}", **kw}))


def make_user(**kw) -> User:
    n = next(_seq)
    defaults = {
        "username": f"user{n}",
        "email": f"user{n}@example.org",
        "password_hash": "x",
        "language": "de",
        "role": UserRoleEnum.USER,
    }
    return add(User(**{**defaults, **kw}))


def make_video(**kw) -> Video:
    n = next(_seq)
    defaults = {
        "name": f"Video {n}",
        "category": VideoCategoriesEnum.OTHER,
        "video_link": f"https://youtu.be/v{n}",
        "upload_date": date(2025, 1, 1),
        "status": VideoStatusEnum.PENDING,
    }
    values = {**defaults, **kw}
    if "channel" not in values and "channel_id" not in values:
        values["channel"] = make_channel()
    return add(Video(**values))


def match_data(**kw) -> dict:
    """Gültige Eingabedaten für ein MATCH-Video."""
    channel = make_channel()
    data = {
        "name": "Finale",
        "category": "match",
        "video_link": "https://www.youtube.com/watch?v=abc",
        "upload_date": "2025-06-20",
        "game_system": GameSystemTypesEnum.STONES.value,
        "channel_id": channel.id,
        "tournament_id": make_tournament().id,
        "team_one_id": make_team().id,
        "team_two_id": make_team().id,
    }
    return {**data, **kw}
