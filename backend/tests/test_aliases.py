from datetime import date

import pytest

from app.extensions import db
from app.models import Team, Tournament, UserRoleEnum, VideoStatusEnum

from .factories import bearer, login, make_account, make_api_key, make_team, make_tournament, make_video

TOURNAMENT = {"name": "World Club Championship Dresden", "city": "Dresden",
              "start_date": "2025-08-01", "end_date": "2025-08-03"}


@pytest.fixture
def moderator(client):
    login(client, make_account(role=UserRoleEnum.MODERATOR))


def test_aliases_are_cleaned_on_create(client, moderator):
    response = client.post("/api/tournaments", json={
        **TOURNAMENT, "aliases": [" WCC ", "WCC", "World Club Championship Dresden", "Club-WM"],
    })
    assert response.status_code == 201, response.get_json()
    assert response.get_json()["item"]["aliases"] == ["WCC", "Club-WM"]


def test_aliases_default_and_null_are_empty(client, moderator):
    assert client.post("/api/teams", json={"name": "A"}).get_json()["item"]["aliases"] == []
    assert client.post("/api/teams", json={"name": "B", "aliases": None}).get_json()["item"]["aliases"] == []


@pytest.mark.parametrize("aliases, field", [
    (["ok", "  "], "aliases.1"),
    (["x" * 256], "aliases.0"),
    ("kein Array", "aliases"),
])
def test_invalid_aliases(client, moderator, aliases, field):
    response = client.post("/api/teams", json={"name": "A", "aliases": aliases})
    assert response.status_code == 400
    assert response.get_json()["errors"][0]["field"] == field


def test_same_alias_on_different_entries_is_allowed(client, moderator):
    assert client.post("/api/teams", json={"name": "A", "aliases": ["X"]}).status_code == 201
    assert client.post("/api/teams", json={"name": "B", "aliases": ["X"]}).status_code == 201


def test_update_replaces_aliases(client, moderator):
    team = make_team(name="Rigor Mortis", aliases=["Rigor"])
    db.session.commit()
    response = client.put(f"/api/teams/{team.id}", json={"name": "Rigor Mortis", "aliases": ["RM"]})
    assert response.get_json()["item"]["aliases"] == ["RM"]
    assert client.get(f"/api/teams/{team.id}").get_json()["item"]["aliases"] == ["RM"]


def test_options_contain_aliases_but_public_video_data_does_not(client):
    team = make_team(name="Rigor Mortis", aliases=["Rigor"])
    tournament = make_tournament(name="DM", aliases=["Deutsche Meisterschaft"])
    video = make_video(status=VideoStatusEnum.APPROVED, team_one=team, tournament=tournament)
    db.session.commit()

    assert client.get("/api/teams/options").get_json()["items"][0]["aliases"] == ["Rigor"]
    assert client.get("/api/tournaments/options").get_json()["items"][0]["aliases"] == [
        "Deutsche Meisterschaft"]
    data = client.get(f"/api/videos/{video.id}").get_json()["video"]
    assert "aliases" not in data["team_one"] and "aliases" not in data["tournament"]
    listed = client.get("/api/videos").get_json()["items"][0]
    assert "aliases" not in listed["team_one"]


def test_home_search_ignores_aliases(client):
    team = make_team(name="Rigor Mortis", aliases=["Totenstarre"])
    make_video(status=VideoStatusEnum.APPROVED, team_one=team)
    db.session.commit()
    assert client.get("/api/videos?team=totenstarre").get_json()["items"] == []
    assert len(client.get("/api/videos?team=rigor").get_json()["items"]) == 1


def test_import_with_aliases_and_skipped_duplicates_keep_aliases(client):
    make_team(name="Pink Pain", aliases=["Pink"])
    db.session.commit()
    key, _ = make_api_key(make_account(role=UserRoleEnum.MODERATOR))

    response = client.post("/api/import", headers=bearer(key), json={
        "teams": [{"name": "Pink Pain", "aliases": ["PP"]}, {"name": "Neu", "aliases": ["N", "N"]}],
        "tournaments": [{**TOURNAMENT, "aliases": ["WCC"]}],
    })

    result = response.get_json()
    assert [t["result"] for t in result["teams"]] == ["skipped", "created"]
    db.session.expire_all()
    assert db.session.get(Team, result["teams"][0]["id"]).aliases == ["Pink"]  # unverändert
    assert db.session.get(Team, result["teams"][1]["id"]).aliases == ["N"]
    assert db.session.get(Tournament, result["tournaments"][0]["id"]).aliases == ["WCC"]


# --- GET /api/videos/links --------------------------------------------------------


def test_video_links_for_moderators_all_status(client):
    make_video(video_link="https://youtu.be/a", status=VideoStatusEnum.PENDING)
    make_video(video_link="https://youtu.be/b", status=VideoStatusEnum.APPROVED)
    make_video(video_link="https://youtu.be/c", status=VideoStatusEnum.DECLINED)
    make_video(video_link="https://youtu.be/d", is_deleted=True)
    db.session.commit()

    assert client.get("/api/videos/links").status_code == 401
    login(client, make_account())
    assert client.get("/api/videos/links").status_code == 403

    key, _ = make_api_key(make_account(role=UserRoleEnum.MODERATOR))
    client.post("/api/auth/logout")
    response = client.get("/api/videos/links", headers=bearer(key))
    assert response.status_code == 200
    assert response.get_json() == {"items": ["https://youtu.be/a", "https://youtu.be/b", "https://youtu.be/c"]}
