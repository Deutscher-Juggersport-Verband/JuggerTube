"""Täglicher Import pro Kanal (auto_import) und die Kanalliste für youtube_feed."""

import pytest

from app.extensions import db
from app.models import Channel, UserRoleEnum
from app.schemas.entities import youtube_channel_id

from .factories import bearer, login, make_account, make_api_key, make_channel

CHANNEL_ID = "UC1EXd2J8aqwiKC64yvIMKGQ"
ID_LINK = f"https://www.youtube.com/channel/{CHANNEL_ID}"


@pytest.fixture
def moderator(client):
    login(client, make_account(role=UserRoleEnum.MODERATOR))


@pytest.mark.parametrize("link, expected", [
    (ID_LINK, CHANNEL_ID),
    ("https://www.youtube.com/@juggertv", None),
    ("https://youtube.com/channel/UC1EXd2J8aqwiKC64yvIMKGQ", None),  # ohne www: anderer Link als im Import
    (f"{ID_LINK}/videos", None),
    ("https://www.youtube.com/channel/UCzukurz", None),
])
def test_youtube_channel_id(link, expected):
    assert youtube_channel_id(link) == expected


def test_auto_import_is_off_by_default_and_can_be_switched(client, moderator):
    created = client.post("/api/channels", json={"name": "Watch JUGGER", "channel_link": ID_LINK})
    assert created.status_code == 201
    item = created.get_json()["item"]
    assert item["auto_import"] is False

    updated = client.put(f"/api/channels/{item['id']}",
                         json={"name": "Watch JUGGER", "channel_link": ID_LINK, "auto_import": True})
    assert updated.status_code == 200
    assert updated.get_json()["item"]["auto_import"] is True
    db.session.expire_all()
    assert db.session.get(Channel, item["id"]).auto_import is True


def test_auto_import_needs_channel_id_link(client, moderator):
    response = client.post("/api/channels", json={
        "name": "Jugger TV", "channel_link": "https://www.youtube.com/@juggertv", "auto_import": True,
    })
    assert response.status_code == 400
    assert [(e["field"], e["code"]) for e in response.get_json()["errors"]] == [("auto_import", "value_error")]

    # ohne Import ist jeder Link erlaubt
    response = client.post("/api/channels", json={
        "name": "Jugger TV", "channel_link": "https://www.youtube.com/@juggertv", "auto_import": None,
    })
    assert response.status_code == 201
    assert response.get_json()["item"]["auto_import"] is False


@pytest.mark.parametrize("role", [None, UserRoleEnum.USER])
def test_auto_import_list_requires_moderator(client, role):
    if role:
        login(client, make_account(role=role))
    assert client.get("/api/channels/auto-import").status_code == (403 if role else 401)


def test_auto_import_list_only_active_switched_on_channels(client):
    make_channel(name="Watch JUGGER", channel_link=ID_LINK, auto_import=True)
    make_channel(name="Jugger Basel", channel_link="https://www.youtube.com/channel/UCvdd5RoFdmzJhBTeesXZ6og",
                 auto_import=True)
    make_channel(name="Aus", channel_link="https://www.youtube.com/channel/UCIp0Z0R5BNYoRTFG-1s5Y9g")
    make_channel(name="Gelöscht", channel_link="https://www.youtube.com/channel/UC3JG4yWBV231GEiEx39CTSQ",
                 auto_import=True, is_deleted=True)
    importer = make_account(role=UserRoleEnum.MODERATOR)
    key, _ = make_api_key(importer)
    db.session.commit()

    response = client.get("/api/channels/auto-import", headers=bearer(key))  # wie der Importer
    assert response.status_code == 200
    items = response.get_json()["items"]
    assert [(c["name"], c["youtube_channel_id"]) for c in items] == [
        ("Jugger Basel", "UCvdd5RoFdmzJhBTeesXZ6og"),
        ("Watch JUGGER", CHANNEL_ID),
    ]
    assert all(c["auto_import"] for c in items)


def test_options_show_auto_import(client):
    make_channel(name="Watch JUGGER", channel_link=ID_LINK, auto_import=True)
    db.session.commit()
    assert client.get("/api/channels/options").get_json()["items"][0]["auto_import"] is True
