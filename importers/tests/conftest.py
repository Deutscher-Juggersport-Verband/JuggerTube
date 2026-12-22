import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"

API = "https://juggertube.test/api"

TEAMS = [
    {"id": 1, "name": "Nexus", "city": None, "is_deleted": False, "aliases": []},
    {"id": 2, "name": "Anima Equorum", "city": None, "is_deleted": False, "aliases": ["Anima"]},
    {"id": 3, "name": "Eclipse", "city": None, "is_deleted": False, "aliases": []},
    {"id": 4, "name": "Rigor Mortis", "city": "Berlin", "is_deleted": False, "aliases": ["Rigor"]},
    {"id": 5, "name": "Schergen von Monasteria", "city": "Münster", "is_deleted": False,
     "aliases": ["Schergen"]},
]
TOURNAMENTS = [
    {"id": 1, "name": "Gussis Rauferei", "city": "Hamburg", "start_date": "2026-05-30",
     "end_date": "2026-05-31", "jtr_link": None, "is_deleted": False, "aliases": []},
    {"id": 2, "name": "Deutsche Meisterschaft", "city": "Berlin", "start_date": "2026-06-19",
     "end_date": "2026-06-21", "jtr_link": None, "is_deleted": False,
     "aliases": ["27. Deutsche Meisterschaft", "DM"]},
    {"id": 3, "name": "Deutsche Meisterschaft", "city": "Berlin", "start_date": "2025-06-14",
     "end_date": "2025-06-15", "jtr_link": None, "is_deleted": False, "aliases": ["DM"]},
]

ENV = {
    "JT_API_URL": API + "/",
    "JT_API_KEY": "jt_test",
    "YOUTUBE_API_KEY": "yt_test",
    "TELEGRAM_BOT_TOKEN": "123:abc",
    "TELEGRAM_CHAT_ID": "42",
}


def fixture_text(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def fixture_json(name: str):
    return json.loads(fixture_text(name))


@pytest.fixture
def env():
    return dict(ENV)


@pytest.fixture(autouse=True)
def youtube_sleeps(monkeypatch):
    """Keine echten Wartezeiten bei YouTube-Wiederholungen; die Pausen werden mitgeschrieben."""
    sleeps: list[float] = []
    monkeypatch.setattr("importers.youtube._sleep", sleeps.append)
    return sleeps
