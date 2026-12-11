from datetime import date
from itertools import count

from app.extensions import db
from app.models.base import utcnow
from app.users import hash_password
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


PASSWORD = "richtig-geheim"


def make_account(role: UserRoleEnum = UserRoleEnum.USER, verified: bool = True, **kw) -> User:
    """Account mit bekanntem Passwort (PASSWORD), standardmäßig bestätigt."""
    values = {"password_hash": hash_password(PASSWORD), "role": role,
              "email_verified_at": utcnow() if verified else None, **kw}
    user = make_user(**values)
    db.session.commit()
    return user


def login(client, user: User, password: str = PASSWORD):
    return client.post("/api/auth/login", json={"login": user.username, "password": password})


def make_api_key(user: User, **kw):
    """API-Key für user; gibt (Klartext-Key, ApiKey) zurück."""
    from app.api.api_keys import new_api_key
    from app.models import ApiKey

    key, key_hash = new_api_key()
    api_key = add(ApiKey(user=user, name=kw.pop("name", "Skript"), key_hash=key_hash, **kw))
    db.session.commit()
    return key, api_key


def bearer(key: str) -> dict:
    return {"Authorization": f"Bearer {key}"}
