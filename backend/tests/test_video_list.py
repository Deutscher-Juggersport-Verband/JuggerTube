from datetime import date, datetime, timedelta

import pytest

from app.extensions import db
from app.models import UserRoleEnum, VideoCategoriesEnum, VideoStatusEnum

from .factories import login, make_account, make_channel, make_team, make_tournament, make_video

APPROVED = VideoStatusEnum.APPROVED


def names(response) -> list[str]:
    assert response.status_code == 200, response.get_json()
    return [v["name"] for v in response.get_json()["items"]]


def approved(**kw):
    return make_video(status=APPROVED, **kw)


@pytest.mark.parametrize("role", [None, UserRoleEnum.USER, UserRoleEnum.MODERATOR])
def test_only_approved_and_not_deleted_for_all_roles(client, role):
    approved(name="Sichtbar")
    make_video(name="Ausstehend", status=VideoStatusEnum.PENDING)
    make_video(name="Abgelehnt", status=VideoStatusEnum.DECLINED)
    approved(name="Gelöscht", is_deleted=True)
    db.session.commit()
    if role:
        login(client, make_account(role=role))

    response = client.get("/api/videos")
    assert names(response) == ["Sichtbar"]
    assert "status" not in response.get_json()["items"][0]


def test_filter_by_name_case_insensitive_and_escaped(client):
    approved(name="Finale DM")
    approved(name="Halbfinale")
    approved(name="100% Jugger")
    approved(name="Anderes")
    db.session.commit()

    assert sorted(names(client.get("/api/videos?name=FINALE"))) == ["Finale DM", "Halbfinale"]
    assert names(client.get("/api/videos?name=%25")) == ["100% Jugger"]


def test_filter_by_team_matches_either_team_and_deleted_teams(client):
    pink = make_team(name="Pink Pain")
    rigor = make_team(name="Rigor Mortis")
    gone = make_team(name="Pinguine", is_deleted=True)
    approved(name="A", team_one=pink, team_two=rigor)
    approved(name="B", team_one=rigor, team_two=gone)
    approved(name="C")
    db.session.commit()

    assert sorted(names(client.get("/api/videos?team=pin"))) == ["A", "B"]
    assert sorted(names(client.get("/api/videos?team=rigor"))) == ["A", "B"]
    assert names(client.get("/api/videos?team=xyz")) == []


def test_filter_by_team_id_matches_either_team(client):
    pink = make_team(name="Pink Pain")
    rigor = make_team(name="Rigor Mortis")
    pinguine = make_team(name="Pinguine")
    approved(name="A", team_one=pink, team_two=rigor)
    approved(name="B", team_one=rigor, team_two=pinguine)
    approved(name="C")
    db.session.commit()

    assert names(client.get(f"/api/videos?team_id={pink.id}")) == ["A"]
    assert sorted(names(client.get(f"/api/videos?team_id={rigor.id}"))) == ["A", "B"]
    assert names(client.get(f"/api/videos?team_id={pinguine.id}")) == ["B"]
    assert names(client.get("/api/videos?team_id=99999")) == []


def test_filter_by_tournament_id(client):
    dm = make_tournament(name="Deutsche Meisterschaft")
    cup = make_tournament(name="Jugger Cup")
    approved(name="Finale", tournament=dm)
    approved(name="Halbfinale", tournament=cup)
    db.session.commit()

    assert names(client.get(f"/api/videos?tournament_id={dm.id}")) == ["Finale"]
    assert names(client.get(f"/api/videos?tournament_id={cup.id}&team_id=99999")) == []


def test_filters_combine_with_and(client):
    channel = make_channel(name="Jugger TV")
    other = make_channel(name="Anders")
    dm = make_tournament(name="Deutsche Meisterschaft")
    approved(name="Finale", category=VideoCategoriesEnum.MATCH, tournament=dm, channel=channel)
    approved(name="Finale Highlights", category=VideoCategoriesEnum.HIGHLIGHTS, tournament=dm, channel=channel)
    approved(name="Finale", category=VideoCategoriesEnum.MATCH, channel=other, video_link="https://youtu.be/o")
    db.session.commit()

    assert len(names(client.get("/api/videos?tournament=meister"))) == 2
    assert names(client.get(
        f"/api/videos?name=finale&tournament=meister&category=match&channel_id={channel.id}"
    )) == ["Finale"]
    assert len(names(client.get(f"/api/videos?channel_id={other.id}"))) == 1


def test_invalid_parameters(client):
    response = client.get(
        "/api/videos?category=quatsch&sort=quatsch&channel_id=x&team_id=-1&tournament_id=1.5"
    )
    assert response.status_code == 400
    assert {e["field"] for e in response.get_json()["errors"]} == {
        "category", "sort", "channel_id", "team_id", "tournament_id"
    }


def test_sorting(client):
    base = datetime(2025, 1, 1)
    approved(name="B", upload_date=date(2025, 3, 1), date_of_recording=date(2024, 5, 1),
             created_at=base + timedelta(days=1))
    approved(name="A", upload_date=date(2025, 1, 1), date_of_recording=None,
             created_at=base + timedelta(days=3))
    approved(name="C", upload_date=date(2025, 2, 1), date_of_recording=date(2023, 5, 1),
             created_at=base + timedelta(days=2))
    db.session.commit()

    assert names(client.get("/api/videos")) == ["A", "C", "B"]  # Standard: JuggerTube neueste
    assert names(client.get("/api/videos?sort=created_desc")) == ["A", "C", "B"]
    assert names(client.get("/api/videos?sort=name_asc")) == ["A", "B", "C"]
    assert names(client.get("/api/videos?sort=name_desc")) == ["C", "B", "A"]
    assert names(client.get("/api/videos?sort=recorded_desc")) == ["B", "C", "A"]  # ohne Datum am Ende
    assert names(client.get("/api/videos?sort=recorded_asc")) == ["C", "B", "A"]
    assert names(client.get("/api/videos?sort=uploaded_desc")) == ["B", "C", "A"]


def test_pagination_applies_to_filtered_result(client):
    for i in range(25):
        approved(name=f"Treffer {i:02d}")
    for i in range(5):
        approved(name=f"Anderes {i}")
    db.session.commit()

    page2 = client.get("/api/videos?name=treffer&sort=name_asc&page=2").get_json()
    assert (page2["total"], page2["pages"], page2["page"]) == (25, 2, 2)
    assert [v["name"] for v in page2["items"]] == [f"Treffer {i}" for i in range(20, 25)]


def test_deleted_references_are_shown(client):
    channel = make_channel(name="Alter Kanal", is_deleted=True)
    approved(channel=channel)
    db.session.commit()
    item = client.get("/api/videos").get_json()["items"][0]
    assert item["channel"]["name"] == "Alter Kanal"
