from datetime import date

import pytest

from app.extensions import db
from app.models import Channel, Team, Tournament, UserRoleEnum, Video, VideoStatusEnum

from .factories import bearer, login, make_account, make_api_key, make_channel, make_team, make_tournament, make_video

MOD = UserRoleEnum.MODERATOR


@pytest.fixture
def key():
    return make_api_key(make_account(role=MOD, username="importer"))[0]


def run(client, key, body):
    response = client.post("/api/import", json=body, headers=bearer(key))
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def match(**kw):
    return {
        "name": "Finale", "category": "match", "video_link": "https://youtu.be/finale",
        "upload_date": "2025-06-20", "game_system": "stones",
        "channel_link": "https://youtube.com/@tv",
        "team_one": "Pink Pain", "team_two": "Rigor Mortis",
        "tournament": {"name": "DM", "start_date": "2025-06-14"},
        **kw,
    }


FULL = {
    "channels": [{"name": "Jugger TV", "channel_link": "https://youtube.com/@tv"}],
    "teams": [{"name": "Pink Pain", "city": "Hamburg"}, {"name": "Rigor Mortis"}],
    "tournaments": [{"name": "DM", "city": "Berlin", "start_date": "2025-06-14", "end_date": "2025-06-15"}],
    "videos": [match()],
}


def test_requires_key_of_moderator(client):
    login(client, make_account(role=UserRoleEnum.ADMIN))  # Session reicht nicht
    response = client.post("/api/import", json=FULL)
    assert response.status_code == 401
    assert response.get_json()["errors"][0]["code"] == "api_key_required"

    user_key, _ = make_api_key(make_account(role=UserRoleEnum.USER))
    assert client.post("/api/import", json=FULL, headers=bearer(user_key)).status_code == 403


def test_imports_everything_and_links_by_features(client, key):
    result = run(client, key, FULL)

    assert result["summary"] == {"created": 5, "skipped": 0, "error": 0}
    assert [e["result"] for e in result["videos"]] == ["created"]
    video = db.session.get(Video, result["videos"][0]["id"])
    assert video.status is VideoStatusEnum.PENDING
    assert video.uploader.username == "importer"
    assert (video.channel.name, video.team_one.name, video.team_two.name, video.tournament.name) == (
        "Jugger TV", "Pink Pain", "Rigor Mortis", "DM")


def test_match_without_recording_date_gets_tournament_start(client, key):
    videos = [
        match(),
        match(video_link="https://youtu.be/leer", date_of_recording=""),
        match(video_link="https://youtu.be/eigenes", date_of_recording="2025-06-15"),
        match(video_link="https://youtu.be/highlights", category="highlights"),
    ]
    result = run(client, key, {**FULL, "videos": videos})
    recorded = [db.session.get(Video, v["id"]).date_of_recording for v in result["videos"]]
    assert recorded == [date(2025, 6, 14), date(2025, 6, 14), date(2025, 6, 15), None]


def test_auto_approve_key_approves_videos(client):
    owner = make_account(role=MOD)
    key, _ = make_api_key(owner, auto_approve=True)
    result = run(client, key, FULL)
    video = db.session.get(Video, result["videos"][0]["id"])
    assert video.status is VideoStatusEnum.APPROVED
    assert video.reviewed_by_id == owner.id and video.reviewed_at is not None


def test_duplicates_are_skipped_and_remain_reference_targets(client, key):
    channel = make_channel(channel_link="https://youtube.com/@tv")
    team = make_team(name="Pink Pain")
    tournament = make_tournament(name="DM", start_date=date(2025, 6, 14), end_date=date(2025, 6, 15))
    existing = make_video(video_link="https://youtu.be/alt", channel=channel)
    make_team(name="Rigor Mortis", is_deleted=True)  # gelöschte zählen nicht
    db.session.commit()

    body = {**FULL, "videos": [match(), match(video_link="https://youtu.be/alt"), match()]}
    result = run(client, key, body)

    assert result["channels"] == [{"index": 0, "result": "skipped", "id": channel.id}]
    assert result["teams"][0] == {"index": 0, "result": "skipped", "id": team.id}
    assert result["teams"][1]["result"] == "created"
    assert result["tournaments"][0] == {"index": 0, "result": "skipped", "id": tournament.id}
    assert [v["result"] for v in result["videos"]] == ["created", "skipped", "skipped"]
    assert result["videos"][1]["id"] == existing.id
    video = db.session.get(Video, result["videos"][0]["id"])
    assert video.team_one_id == team.id and video.channel_id == channel.id
    assert result["summary"] == {"created": 2, "skipped": 5, "error": 0}


def test_partial_import_with_errors_per_entry(client, key):
    body = {
        "channels": [{"name": "Ohne Link"}, {"name": "Jugger TV", "channel_link": "https://youtube.com/@tv"}],
        "teams": ["kein Objekt", {"name": "Pink Pain"}],
        "tournaments": [{"name": "DM", "city": "Berlin", "start_date": "2025-06-15", "end_date": "2025-06-14"}],
        "videos": [
            match(),  # Turnier konnte nicht angelegt werden, Team 2 fehlt
            match(name="Lied", category="song", video_link="https://youtu.be/lied"),  # Teams/Turnier ignoriert
            {"name": "Bericht", "category": "reports", "video_link": "https://youtu.be/b",
             "upload_date": "2025-01-01"},
        ],
    }
    result = run(client, key, body)

    assert result["channels"][0]["result"] == "error"
    assert result["channels"][0]["errors"][0]["field"] == "channel_link"
    assert result["channels"][1]["result"] == "created"
    assert result["teams"][0]["errors"][0]["code"] == "invalid_entry"
    assert result["tournaments"][0]["errors"][0]["field"] == "end_date"

    first = {(e["field"], e["code"]) for e in result["videos"][0]["errors"]}
    assert first == {("team_two", "not_found"), ("tournament", "not_found")}
    assert result["videos"][1]["result"] == "created"
    third = {(e["field"], e["code"]) for e in result["videos"][2]["errors"]}
    assert third == {("channel_link", "missing"), ("topic", "missing")}

    assert db.session.query(Channel).count() == 1
    assert db.session.query(Team).count() == 1
    assert db.session.query(Tournament).count() == 0
    assert [v.name for v in db.session.query(Video)] == ["Lied"]


def test_duplicates_within_the_same_import(client, key):
    body = {"teams": [{"name": "A"}, {"name": "A"}], "videos": []}
    result = run(client, key, body)
    assert [t["result"] for t in result["teams"]] == ["created", "skipped"]
    assert result["teams"][1]["id"] == result["teams"][0]["id"]


def test_more_than_500_entries_imports_nothing(client, key):
    body = {"teams": [{"name": f"T{i}"} for i in range(300)],
            "channels": [{"name": f"C{i}", "channel_link": f"https://y.t/@c{i}"} for i in range(201)]}
    response = client.post("/api/import", json=body, headers=bearer(key))
    assert response.status_code == 400
    error = response.get_json()["errors"][0]
    assert error["code"] == "too_many_entries" and error["ctx"] == {"max": 500, "count": 501}
    assert db.session.query(Team).count() == 0

    body["channels"] = body["channels"][:200]
    assert run(client, key, body)["summary"]["created"] == 500


def test_invalid_body(client, key):
    assert client.post("/api/import", json=[1], headers=bearer(key)).status_code == 400
    response = client.post("/api/import", json={"teams": {"name": "A"}}, headers=bearer(key))
    assert response.status_code == 400
    assert response.get_json()["errors"][0]["field"] == "teams"
