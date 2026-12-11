import pytest

from app.extensions import db
from app.models import ApiKey, UserRoleEnum, VideoStatusEnum

from .factories import bearer, login, make_account, make_api_key, match_data

MOD = UserRoleEnum.MODERATOR
ADMIN = UserRoleEnum.ADMIN


def fresh_key(key_id) -> ApiKey:
    db.session.expire_all()
    return db.session.get(ApiKey, key_id)


# --- Kontoseite: erzeugen, auflisten, widerrufen --------------------------------


@pytest.mark.parametrize("role", [None, UserRoleEnum.USER])
def test_key_management_requires_moderator(client, role):
    if role:
        login(client, make_account(role=role))
    expected = 403 if role else 401
    assert client.get("/api/account/api-keys").status_code == expected
    assert client.post("/api/account/api-keys", json={"name": "x"}).status_code == expected


def test_create_shows_key_once_and_stores_hash(client):
    user = make_account(role=MOD)
    login(client, user)

    response = client.post("/api/account/api-keys", json={"name": "Scraper"})

    assert response.status_code == 201
    data = response.get_json()
    key = data["key"]
    assert key.startswith("jt_") and len(key) > 40
    assert data["item"]["name"] == "Scraper" and data["item"]["auto_approve"] is False
    stored = fresh_key(data["item"]["id"])
    assert stored.key_hash != key and key not in stored.key_hash
    listed = client.get("/api/account/api-keys").get_json()["items"]
    assert [k["name"] for k in listed] == ["Scraper"]
    assert "key" not in listed[0] and "key_hash" not in listed[0]


def test_create_requires_name(client):
    login(client, make_account(role=MOD))
    response = client.post("/api/account/api-keys", json={"name": " "})
    assert response.status_code == 400
    assert response.get_json()["errors"][0]["field"] == "name"


def test_revoke_own_key_only(client):
    user = make_account(role=MOD)
    other_key, other = make_api_key(make_account(role=MOD))
    key, api_key = make_api_key(user)
    login(client, user)

    assert client.delete(f"/api/account/api-keys/{other.id}").status_code == 404
    response = client.delete(f"/api/account/api-keys/{api_key.id}")
    assert response.status_code == 200
    assert response.get_json()["item"]["revoked_at"] is not None

    client.post("/api/auth/logout")
    assert client.get("/api/auth/me", headers=bearer(key)).status_code == 401
    assert client.get("/api/auth/me", headers=bearer(other_key)).status_code == 200


# --- Bearer-Authentifizierung ----------------------------------------------------


def test_key_has_rights_of_owner_and_updates_last_used(client):
    key, api_key = make_api_key(make_account(role=MOD, username="mod"))
    response = client.get("/api/auth/me", headers=bearer(key))
    assert response.get_json()["user"]["username"] == "mod"
    assert fresh_key(api_key.id).last_used_at is not None
    assert client.get("/api/videos/review?status=pending", headers=bearer(key)).status_code == 200


def test_key_follows_current_role_of_owner(client):
    owner = make_account(role=MOD)
    key, _ = make_api_key(owner)
    owner.role = UserRoleEnum.USER
    db.session.commit()
    assert client.get("/api/videos/review?status=pending", headers=bearer(key)).status_code == 403


@pytest.mark.parametrize("change", ["unknown", "deleted_owner"])
def test_invalid_key_is_401_without_session_fallback(client, change):
    owner = make_account(role=MOD)
    key, _ = make_api_key(owner)
    if change == "unknown":
        key = "jt_falsch"
    else:
        owner.is_deleted = True
        db.session.commit()
    login(client, make_account(role=ADMIN))  # Session vorhanden, zählt nicht

    response = client.get("/api/auth/me", headers=bearer(key))
    assert response.status_code == 401
    assert response.get_json()["errors"][0]["code"] == "invalid_api_key"
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize("role, status", [(MOD, "approved"), (ADMIN, "approved"), (UserRoleEnum.USER, "pending")])
def test_single_video_with_key(client, role, status):
    key, _ = make_api_key(make_account(role=role))
    response = client.post("/api/videos", json=match_data(), headers=bearer(key))
    assert response.status_code == 201
    assert response.get_json()["video"]["status"] == status


# --- auto_approve (nur ADMIN) ----------------------------------------------------


def test_auto_approve_only_admin(client):
    mod = make_account(role=MOD)
    _, api_key = make_api_key(mod)
    login(client, mod)
    assert client.patch(f"/api/admin/api-keys/{api_key.id}", json={"auto_approve": True}).status_code == 403

    admin = make_account(role=ADMIN)
    login(client, admin)
    response = client.patch(f"/api/admin/api-keys/{api_key.id}", json={"auto_approve": True})
    assert response.status_code == 200
    assert fresh_key(api_key.id).auto_approve is True

    _, own = make_api_key(admin)
    assert client.patch(f"/api/admin/api-keys/{own.id}", json={"auto_approve": True}).status_code == 200
    bad = client.patch(f"/api/admin/api-keys/{own.id}", json={"auto_approve": "ja"})
    assert bad.status_code == 400


def test_admin_lists_keys_per_user_and_count(client):
    mod = make_account(role=MOD, username="mod")
    make_api_key(mod, name="A")
    _, revoked = make_api_key(mod, name="B")
    revoked.revoked_at = revoked.created_at
    db.session.commit()
    login(client, make_account(role=ADMIN))

    items = client.get(f"/api/admin/users/{mod.id}/api-keys").get_json()["items"]
    assert [k["name"] for k in items] == ["A", "B"]  # aktive zuerst
    users = client.get("/api/admin/users").get_json()["items"]
    assert next(u for u in users if u["username"] == "mod")["api_key_count"] == 2
    assert client.get("/api/admin/users/99999/api-keys").status_code == 404


def test_key_video_with_auto_approve_does_not_matter_for_single_submission(client):
    key, _ = make_api_key(make_account(role=MOD), auto_approve=False)
    response = client.post("/api/videos", json=match_data(), headers=bearer(key))
    assert response.get_json()["video"]["status"] == VideoStatusEnum.APPROVED.value
