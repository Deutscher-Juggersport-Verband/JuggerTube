import pytest

from app.extensions import db
from app.models import Channel, Team, Tournament, UserRoleEnum

from .factories import login, make_account, make_channel, make_team, make_tournament, make_video

ENTITY_DATA = {
    "tournaments": {"name": "DM", "city": "Berlin", "start_date": "2025-06-14",
                    "end_date": "2025-06-15", "jtr_link": "https://turniere.jugger.org/1"},
    "teams": {"name": "Pink Pain", "city": "Hamburg"},
    "channels": {"name": "Jugger TV", "channel_link": "https://youtube.com/@juggertv"},
}
MODELS = {"tournaments": Tournament, "teams": Team, "channels": Channel}


@pytest.fixture
def moderator(client):
    login(client, make_account(role=UserRoleEnum.MODERATOR))


@pytest.mark.parametrize("path", ENTITY_DATA)
@pytest.mark.parametrize("role", [None, UserRoleEnum.USER])
def test_write_and_list_require_moderator(client, path, role):
    if role:
        login(client, make_account(role=role))
    expected = 403 if role else 401
    assert client.post(f"/api/{path}", json=ENTITY_DATA[path]).status_code == expected
    assert client.get(f"/api/{path}").status_code == expected
    assert client.put(f"/api/{path}/1", json=ENTITY_DATA[path]).status_code == expected
    assert client.delete(f"/api/{path}/1").status_code == expected


@pytest.mark.parametrize("path", ENTITY_DATA)
def test_create_update_delete(client, moderator, path):
    created = client.post(f"/api/{path}", json=ENTITY_DATA[path])
    assert created.status_code == 201, created.get_json()
    item = created.get_json()["item"]

    changed = {**ENTITY_DATA[path], "name": "Neuer Name"}
    updated = client.put(f"/api/{path}/{item['id']}", json=changed)
    assert updated.status_code == 200
    assert updated.get_json()["item"]["name"] == "Neuer Name"
    assert client.get(f"/api/{path}/{item['id']}").get_json()["item"]["name"] == "Neuer Name"

    assert client.delete(f"/api/{path}/{item['id']}").status_code == 204
    db.session.expire_all()
    assert db.session.get(MODELS[path], item["id"]).is_deleted is True
    assert client.get(f"/api/{path}/{item['id']}").status_code == 404
    assert client.get(f"/api/{path}/options").get_json()["items"] == []


@pytest.mark.parametrize("path", ENTITY_DATA)
def test_duplicate_is_conflict_but_deleted_entries_do_not_count(client, moderator, path):
    first = client.post(f"/api/{path}", json=ENTITY_DATA[path]).get_json()["item"]
    duplicate = client.post(f"/api/{path}", json=ENTITY_DATA[path])
    assert duplicate.status_code == 409
    assert {e["code"] for e in duplicate.get_json()["errors"]} == {"taken"}

    client.delete(f"/api/{path}/{first['id']}")
    assert client.post(f"/api/{path}", json=ENTITY_DATA[path]).status_code == 201


def test_update_to_taken_name_is_conflict(client, moderator):
    make_team(name="A")
    team = make_team(name="B")
    db.session.commit()
    response = client.put(f"/api/teams/{team.id}", json={"name": "A"})
    assert response.status_code == 409
    assert response.get_json()["errors"][0]["field"] == "name"


def test_validation_errors(client, moderator):
    response = client.post("/api/tournaments", json={"name": "DM", "city": "Berlin",
                                                     "start_date": "2025-06-15",
                                                     "end_date": "2025-06-14"})
    assert response.status_code == 400
    assert response.get_json()["errors"][0]["field"] == "end_date"


def test_list_sorting_and_pagination(client, moderator):
    from datetime import date

    for i in range(25):
        make_team(name=f"Team {i:02d}")
    make_tournament(name="Alt", start_date=date(2020, 1, 1), end_date=date(2020, 1, 1))
    make_tournament(name="Neu", start_date=date(2026, 1, 1), end_date=date(2026, 1, 1))
    make_team(name="Gelöscht", is_deleted=True)
    db.session.commit()

    page1 = client.get("/api/teams").get_json()
    page2 = client.get("/api/teams?page=2").get_json()
    assert (page1["total"], page1["pages"], len(page1["items"])) == (25, 2, 20)
    assert page1["items"][0]["name"] == "Team 00"
    assert len(page2["items"]) == 5

    tournaments = client.get("/api/tournaments").get_json()["items"]
    assert [t["name"] for t in tournaments] == ["Neu", "Alt"]  # start_date absteigend


def test_options_are_public_and_exclude_deleted(client):
    make_channel(name="B")
    make_channel(name="A")
    make_channel(name="Weg", is_deleted=True)
    db.session.commit()

    response = client.get("/api/channels/options")
    assert response.status_code == 200
    assert [c["name"] for c in response.get_json()["items"]] == ["A", "B"]


def test_deleting_entity_keeps_videos(client, moderator):
    channel = make_channel()
    video = make_video(channel=channel)
    db.session.commit()

    client.delete(f"/api/channels/{channel.id}")

    db.session.expire_all()
    assert video.is_deleted is False
    assert video.channel_id == channel.id
