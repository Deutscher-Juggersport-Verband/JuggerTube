import pytest

from app.extensions import db
from app.models import UserRoleEnum, Video, VideoCategoriesEnum, VideoStatusEnum

from .factories import (
    login,
    make_account,
    make_channel,
    make_team,
    make_tournament,
    make_video,
    match_data,
)


def submit(client, **changes):
    return client.post("/api/videos", json=match_data(**changes))


def stored(video_id: int) -> Video:
    db.session.expire_all()
    return db.session.get(Video, video_id)


# --- Einreichen ----------------------------------------------------------------


def test_guest_submission_is_pending_and_anonymous(client):
    response = submit(client)

    assert response.status_code == 201
    data = response.get_json()["video"]
    assert data["status"] == "pending"
    assert "uploader" not in data  # interne Felder nur für MODERATOR/ADMIN
    video = stored(data["id"])
    assert video.uploader_id is None
    assert video.reviewed_by_id is None and video.reviewed_at is None


def test_user_submission_is_pending_with_uploader(client):
    user = make_account()
    login(client, user)
    video = stored(submit(client).get_json()["video"]["id"])
    assert video.status is VideoStatusEnum.PENDING
    assert video.uploader_id == user.id


@pytest.mark.parametrize("role", [UserRoleEnum.MODERATOR, UserRoleEnum.ADMIN])
def test_moderator_submission_is_approved_and_reviewed(client, role):
    moderator = make_account(role=role)
    login(client, moderator)
    video = stored(submit(client).get_json()["video"]["id"])
    assert video.status is VideoStatusEnum.APPROVED
    assert video.reviewed_by_id == moderator.id
    assert video.reviewed_at is not None


def test_submission_missing_category_fields(client):
    response = client.post("/api/videos", json={
        "name": "X", "category": "reports", "video_link": "https://youtu.be/x",
        "upload_date": "2025-01-01", "channel_id": make_channel().id,
    })
    assert response.status_code == 400
    assert response.get_json()["errors"] == [
        {"field": "topic", "code": "missing", "message": "Field required for category reports"}
    ]


def test_submission_requires_existing_not_deleted_references(client):
    deleted_team = make_team(is_deleted=True)
    db.session.commit()
    response = submit(client, team_one_id=deleted_team.id, tournament_id=99999)
    assert response.status_code == 400
    assert {(e["field"], e["code"]) for e in response.get_json()["errors"]} == {
        ("team_one_id", "not_found"), ("tournament_id", "not_found")}


def test_duplicate_video_link_is_conflict(client):
    make_video(video_link="https://www.youtube.com/watch?v=abc")
    db.session.commit()
    response = submit(client)
    assert response.status_code == 409
    assert response.get_json()["errors"][0]["field"] == "video_link"


# --- Lesen, Bearbeiten, Löschen ------------------------------------------------


def test_get_video_visibility(client):
    pending = make_video(status=VideoStatusEnum.PENDING)
    approved = make_video(status=VideoStatusEnum.APPROVED)
    db.session.commit()

    assert client.get(f"/api/videos/{pending.id}").status_code == 404
    data = client.get(f"/api/videos/{approved.id}").get_json()["video"]
    assert "status" not in data and "uploader" not in data

    login(client, make_account(role=UserRoleEnum.MODERATOR))
    data = client.get(f"/api/videos/{pending.id}").get_json()["video"]
    assert data["status"] == "pending"
    assert {"uploader", "reviewed_by", "reviewed_at", "created_at"} <= data.keys()


def test_update_requires_moderator(client):
    video = make_video()
    db.session.commit()
    login(client, make_account())
    assert client.put(f"/api/videos/{video.id}", json={"name": "X"}).status_code == 403
    assert client.delete(f"/api/videos/{video.id}").status_code == 403


def test_update_keeps_status_and_clears_fields_on_category_change(client):
    login(client, make_account(role=UserRoleEnum.MODERATOR))
    video_id = submit(client).get_json()["video"]["id"]

    response = client.put(f"/api/videos/{video_id}",
                          json={"category": "sparbuilding", "weapon_type": "chain"})

    assert response.status_code == 200, response.get_json()
    video = stored(video_id)
    assert video.status is VideoStatusEnum.APPROVED
    assert video.category is VideoCategoriesEnum.SPARBUILDING
    assert (video.tournament_id, video.team_one_id, video.team_two_id, video.game_system) == (
        None, None, None, None)


def test_update_allows_unchanged_reference_to_deleted_entry(client):
    login(client, make_account(role=UserRoleEnum.MODERATOR))
    video_id = submit(client).get_json()["video"]["id"]
    video = stored(video_id)
    video.channel.is_deleted = True
    db.session.commit()

    assert client.put(f"/api/videos/{video_id}", json={"name": "Neu"}).status_code == 200

    other_deleted = make_channel(is_deleted=True)
    db.session.commit()
    changed = client.put(f"/api/videos/{video_id}", json={"channel_id": other_deleted.id})
    assert changed.status_code == 400
    assert changed.get_json()["errors"][0] == {
        "field": "channel_id", "code": "not_found", "message": "Entry does not exist"}


def test_delete_video(client):
    login(client, make_account(role=UserRoleEnum.MODERATOR))
    video = make_video()
    db.session.commit()
    assert client.delete(f"/api/videos/{video.id}").status_code == 204
    assert stored(video.id).is_deleted is True
    assert client.get(f"/api/videos/{video.id}").status_code == 404


# --- Freigabe ------------------------------------------------------------------


@pytest.mark.parametrize(
    "start, action, expected",
    [
        (VideoStatusEnum.PENDING, "approve", 200),
        (VideoStatusEnum.PENDING, "decline", 200),
        (VideoStatusEnum.DECLINED, "approve", 200),
        (VideoStatusEnum.DECLINED, "decline", 409),
        (VideoStatusEnum.APPROVED, "approve", 409),
        (VideoStatusEnum.APPROVED, "decline", 409),
    ],
)
def test_review_transitions(client, start, action, expected):
    moderator = make_account(role=UserRoleEnum.MODERATOR)
    login(client, moderator)
    video = make_video(status=start)
    db.session.commit()

    response = client.post(f"/api/videos/{video.id}/{action}")

    assert response.status_code == expected
    if expected == 200:
        reviewed = stored(video.id)
        assert reviewed.status.value == ("approved" if action == "approve" else "declined")
        assert reviewed.reviewed_by_id == moderator.id
        assert reviewed.reviewed_at is not None


def test_review_requires_moderator(client):
    video = make_video()
    db.session.commit()
    login(client, make_account())
    assert client.post(f"/api/videos/{video.id}/approve").status_code == 403
    assert client.get("/api/videos/review").status_code == 403


def test_review_lists(client):
    login(client, make_account(role=UserRoleEnum.MODERATOR))
    for i in range(22):
        make_video(name=f"P{i:02d}", status=VideoStatusEnum.PENDING)
    make_video(name="D", status=VideoStatusEnum.DECLINED)
    make_video(name="A", status=VideoStatusEnum.APPROVED)
    make_video(name="Weg", status=VideoStatusEnum.PENDING, is_deleted=True)
    db.session.commit()

    pending = client.get("/api/videos/review?status=pending").get_json()
    assert pending["total"] == 22
    assert len(pending["items"]) == 20
    assert pending["items"][0]["name"] == "P00"  # älteste zuerst
    assert client.get("/api/videos/review?status=pending&page=2").get_json()["items"][-1]["name"] == "P21"

    declined = client.get("/api/videos/review?status=declined").get_json()
    assert [v["name"] for v in declined["items"]] == ["D"]
    assert client.get("/api/videos/review?status=approved").status_code == 400


# --- Eigene Einreichungen ------------------------------------------------------


def test_own_videos(client):
    user = make_account()
    other = make_account()
    make_video(name="Meins", uploader=user, status=VideoStatusEnum.DECLINED)
    make_video(name="Gelöscht", uploader=user, is_deleted=True)
    make_video(name="Fremd", uploader=other)
    db.session.commit()

    assert client.get("/api/account/videos").status_code == 401
    login(client, user)
    data = client.get("/api/account/videos").get_json()
    assert [(v["name"], v["status"]) for v in data["items"]] == [("Meins", "declined")]
