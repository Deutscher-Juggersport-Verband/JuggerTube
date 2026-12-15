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


def test_same_team_alias_on_different_teams_is_allowed(client, moderator):
    assert client.post("/api/teams", json={"name": "A", "aliases": ["X"]}).status_code == 201
    assert client.post("/api/teams", json={"name": "B", "aliases": ["X"]}).status_code == 201


def test_tournament_alias_used_by_other_tournament_in_same_year_is_rejected(client, moderator):
    make_tournament(name="World Club Championship Dresden", start_date=date(2025, 8, 1),
                    end_date=date(2025, 8, 3), aliases=["WCC"])
    make_tournament(name="Deutsche Meisterschaft", start_date=date(2025, 6, 1),
                    end_date=date(2025, 6, 2))
    db.session.commit()

    response = client.post("/api/tournaments", json={
        "name": "Winter Cup", "city": "Berlin", "start_date": "2025-12-01", "end_date": "2025-12-01",
        "aliases": ["ok", "wcc", "deutsche-meisterschaft"],  # normalisiert wie die Importer
    })
    assert response.status_code == 409
    errors = response.get_json()["errors"]
    assert [(e["code"], e["field"], e["conflict"]) for e in errors] == [
        ("alias_taken", "aliases.1", "World Club Championship Dresden"),
        ("alias_taken", "aliases.2", "Deutsche Meisterschaft"),
    ]
    assert errors[0]["conflict_start_date"] == "2025-08-01"


def test_tournament_alias_allowed_in_other_year_for_deleted_and_for_itself(client, moderator):
    make_tournament(name="WCC 2024", start_date=date(2024, 8, 1), end_date=date(2024, 8, 3), aliases=["WCC"])
    make_tournament(name="Alt", start_date=date(2025, 1, 1), end_date=date(2025, 1, 1),
                    aliases=["WCC"], is_deleted=True)
    db.session.commit()

    response = client.post("/api/tournaments", json={**TOURNAMENT, "aliases": ["WCC"]})
    assert response.status_code == 201, response.get_json()
    tournament_id = response.get_json()["item"]["id"]
    # erneutes Speichern mit unveränderten Aliasen kollidiert nicht mit sich selbst
    assert client.put(f"/api/tournaments/{tournament_id}", json={**TOURNAMENT, "aliases": ["WCC"]}).status_code == 200


def test_import_reports_tournament_alias_conflicts(client):
    key, _ = make_api_key(make_account(role=UserRoleEnum.MODERATOR))
    response = client.post("/api/import", headers=bearer(key), json={"tournaments": [
        {**TOURNAMENT, "aliases": ["WCC"]},
        {**TOURNAMENT, "name": "Winter Cup", "aliases": ["WCC"]},
    ]})
    result = response.get_json()["tournaments"]
    assert [t["result"] for t in result] == ["created", "error"]
    assert result[1]["errors"][0]["code"] == "alias_taken"


def test_list_search_by_name_and_aliases(client, moderator):
    make_team(name="Rigor Mortis", aliases=["Totenstarre"])
    make_team(name="Pink Pain")
    make_tournament(name="Deutsche Meisterschaft", aliases=["DM"])
    db.session.commit()

    def names(url):
        return [item["name"] for item in client.get(url).get_json()["items"]]

    assert names("/api/teams?q=rigor") == ["Rigor Mortis"]
    assert names("/api/teams?q=TOTEN") == ["Rigor Mortis"]
    assert names("/api/teams?q=toten&aliases=0") == []
    assert names("/api/teams?q=%25") == []  # Platzhalter werden maskiert
    assert names("/api/teams") == ["Pink Pain", "Rigor Mortis"]
    assert names("/api/tournaments?q=dm") == ["Deutsche Meisterschaft"]
    assert client.get("/api/teams?q=pink").get_json()["total"] == 1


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
