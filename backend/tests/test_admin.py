from datetime import date, datetime, timedelta

import pytest

from app.extensions import db
from app.models import Channel, Team, Tournament, User, UserRoleEnum, Video, VideoStatusEnum

from .factories import (
    bearer,
    login,
    make_account,
    make_api_key,
    make_channel,
    make_team,
    make_tournament,
    make_user,
    make_video,
)

ADMIN = UserRoleEnum.ADMIN


@pytest.fixture
def admin(client):
    user = make_account(role=ADMIN, username="aaa-admin")
    login(client, user)
    return user


def set_role(client, user, role):
    return client.put(f"/api/admin/users/{user.id}/role", json={"role": role})


def fresh(model, obj_id):
    db.session.expire_all()
    return db.session.get(model, obj_id)


# --- Zugriff ----------------------------------------------------------------------


@pytest.mark.parametrize("role", [None, UserRoleEnum.USER, UserRoleEnum.MODERATOR])
def test_admin_endpoints_require_admin(client, role):
    target = make_account()
    if role:
        login(client, make_account(role=role))
    expected = 403 if role else 401
    assert client.get("/api/admin/users").status_code == expected
    assert set_role(client, target, "moderator").status_code == expected
    assert client.delete(f"/api/admin/users/{target.id}").status_code == expected
    assert fresh(User, target.id).is_deleted is False
    assert client.get("/api/admin/deleted/teams").status_code == expected
    assert client.post("/api/admin/deleted/teams/1/restore").status_code == expected


# --- Nutzerverwaltung -------------------------------------------------------------


def test_user_list_contains_unverified_not_deleted_sorted(client, admin):
    make_account(username="zora")
    make_account(username="bert", verified=False)
    make_account(username="weg", is_deleted=True)
    for i in range(20):
        make_user(username=f"m{i:02d}")
    db.session.commit()

    data = client.get("/api/admin/users").get_json()
    assert data["total"] == 23
    names = [u["username"] for u in data["items"]]
    assert names[:2] == ["aaa-admin", "bert"]
    assert "weg" not in names
    bert = data["items"][1]
    assert bert["verified"] is False
    assert {"email", "name", "role", "created_at"} <= bert.keys()
    assert "password_hash" not in bert
    assert client.get("/api/admin/users?page=2").get_json()["items"][-1]["username"] == "zora"


@pytest.mark.parametrize("role", ["moderator", "admin", "user"])
def test_admin_can_set_roles(client, admin, role):
    target = make_account(role=UserRoleEnum.MODERATOR if role == "user" else UserRoleEnum.USER)
    response = set_role(client, target, role)
    assert response.status_code == 200
    assert response.get_json()["user"]["role"] == role
    assert fresh(User, target.id).role.value == role


def test_cannot_demote_other_admin(client, admin):
    other = make_account(role=ADMIN)
    response = set_role(client, other, "moderator")
    assert response.status_code == 403
    assert response.get_json()["errors"][0]["code"] == "admin_protected"
    assert fresh(User, other.id).role is ADMIN
    assert set_role(client, other, "admin").status_code == 200  # unverändert ist erlaubt


def test_self_demotion_only_with_other_admin(client, admin):
    response = set_role(client, admin, "user")
    assert response.status_code == 409
    assert response.get_json()["errors"][0]["code"] == "last_admin"

    # gelöschte ADMINs zählen nicht
    make_account(role=ADMIN, is_deleted=True)
    assert set_role(client, admin, "user").status_code == 409

    make_account(role=ADMIN)
    assert set_role(client, admin, "moderator").status_code == 200
    assert fresh(User, admin.id).role is UserRoleEnum.MODERATOR
    # danach kein Zugriff mehr auf Admin-Seiten
    assert client.get("/api/admin/users").status_code == 403


def test_role_change_validation_and_missing_user(client, admin):
    target = make_account()
    response = set_role(client, target, "superuser")
    assert response.status_code == 400
    assert response.get_json()["errors"][0]["field"] == "role"
    gone = make_account(is_deleted=True)
    assert set_role(client, gone, "moderator").status_code == 404
    assert client.put("/api/admin/users/99999/role", json={"role": "user"}).status_code == 404


@pytest.mark.parametrize("role", [UserRoleEnum.USER, UserRoleEnum.MODERATOR])
def test_admin_deletes_account_soft_and_ends_access(app, client, admin, role):
    target = make_account(role=role, username="weg-damit")
    key, _ = make_api_key(target)
    video = make_video(uploader=target)
    db.session.commit()
    other_client = app.test_client()
    login(other_client, target)
    assert other_client.get("/api/account").status_code == 200

    assert client.delete(f"/api/admin/users/{target.id}").status_code == 204

    user = fresh(User, target.id)
    assert user.is_deleted is True
    assert fresh(Video, video.id).uploader_id == target.id  # eingereichte Videos bleiben
    assert other_client.get("/api/account").status_code == 401  # Sessions beendet
    assert client.get("/api/auth/me", headers=bearer(key)).status_code == 401
    assert login(app.test_client(), target).status_code != 200
    usernames = [u["username"] for u in client.get("/api/admin/users").get_json()["items"]]
    assert "weg-damit" not in usernames
    deleted = client.get("/api/admin/deleted/users").get_json()["items"]
    assert [u["username"] for u in deleted] == ["weg-damit"]

    # wiederherstellbar wie selbst gelöschte Konten
    assert client.post(f"/api/admin/deleted/users/{target.id}/restore").status_code == 200
    assert login(app.test_client(), target).status_code == 200


def test_admin_can_delete_unverified_account(client, admin):
    target = make_account(verified=False)
    assert client.delete(f"/api/admin/users/{target.id}").status_code == 204
    assert fresh(User, target.id).is_deleted is True


def test_cannot_delete_other_admin_or_own_account(client, admin):
    other = make_account(role=ADMIN)
    response = client.delete(f"/api/admin/users/{other.id}")
    assert response.status_code == 403
    assert response.get_json()["errors"][0]["code"] == "admin_protected"
    assert fresh(User, other.id).is_deleted is False

    response = client.delete(f"/api/admin/users/{admin.id}")
    assert response.status_code == 403
    assert response.get_json()["errors"][0]["code"] == "own_account"
    assert fresh(User, admin.id).is_deleted is False


def test_delete_missing_or_deleted_user_is_404(client, admin):
    gone = make_account(is_deleted=True)
    assert client.delete(f"/api/admin/users/{gone.id}").status_code == 404
    assert client.delete("/api/admin/users/99999").status_code == 404


# --- Gelöschte Einträge -----------------------------------------------------------


def test_deleted_lists_per_type_sorted_by_deletion(client, admin):
    now = datetime(2026, 1, 1)
    make_team(name="Alt gelöscht", is_deleted=True, updated_at=now)
    make_team(name="Neu gelöscht", is_deleted=True, updated_at=now + timedelta(days=1))
    make_team(name="Aktiv")
    make_video(name="Gelöschtes Video", is_deleted=True, status=VideoStatusEnum.DECLINED)
    make_account(username="weg", is_deleted=True)
    db.session.commit()

    teams = client.get("/api/admin/deleted/teams").get_json()
    assert [t["name"] for t in teams["items"]] == ["Neu gelöscht", "Alt gelöscht"]
    videos = client.get("/api/admin/deleted/videos").get_json()["items"]
    assert videos[0]["name"] == "Gelöschtes Video"
    assert videos[0]["status"] == "declined"  # interne Felder
    users = client.get("/api/admin/deleted/users").get_json()["items"]
    assert [u["username"] for u in users] == ["weg"]
    assert client.get("/api/admin/deleted/quatsch").status_code == 404


def test_deleted_list_pagination(client, admin):
    for i in range(21):
        make_channel(is_deleted=True)
    db.session.commit()
    data = client.get("/api/admin/deleted/channels?page=2").get_json()
    assert (data["total"], data["pages"], len(data["items"])) == (21, 2, 1)


@pytest.mark.parametrize("kind, factory, model", [
    ("teams", lambda **kw: make_team(name="X", **kw), Team),
    ("channels", lambda **kw: make_channel(channel_link="https://y.t/@x", **kw), Channel),
    ("tournaments", lambda **kw: make_tournament(name="X", start_date=date(2025, 1, 1),
                                                 end_date=date(2025, 1, 1), **kw), Tournament),
    ("videos", lambda **kw: make_video(video_link="https://youtu.be/x", **kw), Video),
])
def test_restore_with_uniqueness_check(client, admin, kind, factory, model):
    deleted = factory(is_deleted=True)
    active = factory()
    db.session.commit()

    conflict = client.post(f"/api/admin/deleted/{kind}/{deleted.id}/restore")
    assert conflict.status_code == 409
    assert {e["code"] for e in conflict.get_json()["errors"]} == {"taken"}
    assert fresh(model, deleted.id).is_deleted is True

    active.is_deleted = True
    db.session.commit()
    restored = client.post(f"/api/admin/deleted/{kind}/{deleted.id}/restore")
    assert restored.status_code == 200
    assert fresh(model, deleted.id).is_deleted is False


def test_restore_video_keeps_status_and_deleted_references(client, admin):
    channel = make_channel(is_deleted=True)
    team = make_team(is_deleted=True)
    video = make_video(channel=channel, team_one=team, status=VideoStatusEnum.PENDING, is_deleted=True)
    db.session.commit()

    assert client.post(f"/api/admin/deleted/videos/{video.id}/restore").status_code == 200
    restored = fresh(Video, video.id)
    assert restored.is_deleted is False
    assert restored.status is VideoStatusEnum.PENDING
    assert (restored.channel_id, restored.team_one_id) == (channel.id, team.id)


def test_restore_user_allows_login_again(client, admin):
    user = make_account(username="rueckkehr")
    login(client, user)
    from .factories import PASSWORD
    client.delete("/api/account", json={"current_password": PASSWORD})
    assert login(client, user).status_code != 200

    login(client, admin)
    assert client.post(f"/api/admin/deleted/users/{user.id}/restore").status_code == 200
    assert login(client, user).status_code == 200


def test_restore_not_deleted_is_404(client, admin):
    team = make_team()
    db.session.commit()
    assert client.post(f"/api/admin/deleted/teams/{team.id}/restore").status_code == 404
