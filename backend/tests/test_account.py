import io
from datetime import timedelta
from pathlib import Path

import pytest
from PIL import Image
from sqlalchemy import select

from app.extensions import db
from app.models import UserRoleEnum, UserSession
from app.models.base import utcnow

from .factories import PASSWORD, login, make_account
from .test_auth import error_codes, error_fields, get_user, token_from


@pytest.fixture
def user(client):
    account = make_account(username="anna", email="anna@example.org", language="de")
    login(client, account)
    return account


def test_account_requires_login(client):
    for method, url in [("get", "/api/account"), ("patch", "/api/account"),
                        ("post", "/api/account/email"), ("post", "/api/account/password"),
                        ("delete", "/api/account"), ("put", "/api/account/picture")]:
        response = getattr(client, method)(url, json={})
        assert response.status_code == 401, url
        assert error_codes(response) == ["not_authenticated"]


def test_get_account(client, user):
    data = client.get("/api/account").get_json()["user"]
    assert data["username"] == "anna"
    assert data["role"] == "user"
    assert data["picture_url"] is None
    assert "password_hash" not in data


def test_update_name_username_language(client, user):
    response = client.patch("/api/account",
                            json={"name": "Anna A.", "username": "anna2", "language": "en"})

    assert response.status_code == 200
    stored = get_user("anna2")
    assert (stored.name, stored.language) == ("Anna A.", "en")

    # nur gesendete Felder ändern sich; leerer Name entfernt den Namen
    client.patch("/api/account", json={"name": ""})
    stored = get_user("anna2")
    assert stored.name is None
    assert stored.language == "en"


def test_update_username_must_be_unique_including_deleted(client, user):
    make_account(username="geloescht", is_deleted=True)
    response = client.patch("/api/account", json={"username": "geloescht"})
    assert response.status_code == 409
    assert error_fields(response) == {"username"}


def test_change_email_uses_pending_email(client, user, outbox):
    response = client.post("/api/account/email",
                           json={"email": "neu@example.org", "current_password": PASSWORD})

    assert response.status_code == 200
    stored = get_user("anna")
    assert stored.email == "anna@example.org"  # alte Adresse bleibt gültig
    assert stored.pending_email == "neu@example.org"
    assert outbox[0].to == "neu@example.org"
    assert "bestätige" in outbox[0].body  # Sprache des Users

    # bis zur Bestätigung Login mit alter Adresse
    client.post("/api/auth/logout")
    old_login = client.post("/api/auth/login",
                            json={"login": "anna@example.org", "password": PASSWORD})
    assert old_login.status_code == 200

    assert client.post("/api/auth/verify-email",
                       json={"token": token_from(outbox[0])}).status_code == 200
    stored = get_user("anna")
    assert stored.email == "neu@example.org"
    assert stored.pending_email is None


def test_change_email_requires_current_password(client, user, outbox):
    response = client.post("/api/account/email",
                           json={"email": "neu@example.org", "current_password": "falsch"})
    assert response.status_code == 400
    assert error_codes(response) == ["wrong_password"]
    assert outbox == []


def test_change_email_to_taken_address(client, user):
    make_account(email="belegt@example.org", is_deleted=True)
    response = client.post("/api/account/email",
                           json={"email": "belegt@example.org", "current_password": PASSWORD})
    assert response.status_code == 409


def test_pending_email_taken_before_confirmation(client, user, outbox):
    client.post("/api/account/email",
                json={"email": "neu@example.org", "current_password": PASSWORD})
    make_account(email="neu@example.org")

    response = client.post("/api/auth/verify-email", json={"token": token_from(outbox[0])})

    assert response.status_code == 409
    assert get_user("anna").email == "anna@example.org"


def test_change_password(client, user):
    wrong = client.post("/api/account/password", json={
        "current_password": "falsch", "new_password": "neues-passwort-1",
        "new_password_confirm": "neues-passwort-1"})
    assert error_codes(wrong) == ["wrong_password"]

    mismatch = client.post("/api/account/password", json={
        "current_password": PASSWORD, "new_password": "neues-passwort-1",
        "new_password_confirm": "anderes-passwort"})
    assert error_fields(mismatch) == {"new_password_confirm"}

    ok = client.post("/api/account/password", json={
        "current_password": PASSWORD, "new_password": "neues-passwort-1",
        "new_password_confirm": "neues-passwort-1"})
    assert ok.status_code == 200
    client.post("/api/auth/logout")
    assert login(client, get_user("anna"), "neues-passwort-1").status_code == 200


def test_delete_account(client, user):
    other_client = client.application.test_client()
    login(other_client, user)

    assert client.delete("/api/account", json={"current_password": "falsch"}).status_code == 400
    response = client.delete("/api/account", json={"current_password": PASSWORD})

    assert response.status_code == 204
    stored = get_user("anna")
    assert stored.is_deleted is True
    assert db.session.scalars(select(UserSession)).all() == []  # alle Sessions beendet
    assert other_client.get("/api/auth/me").get_json() == {"user": None}
    assert login(client, stored).status_code == 401


def test_last_admin_cannot_delete_account(client):
    admin = make_account(role=UserRoleEnum.ADMIN)
    make_account(role=UserRoleEnum.ADMIN, is_deleted=True)  # gelöschte zählen nicht
    login(client, admin)

    response = client.delete("/api/account", json={"current_password": PASSWORD})

    assert response.status_code == 409
    assert error_codes(response) == ["last_admin"]

    make_account(role=UserRoleEnum.ADMIN)
    assert client.delete("/api/account",
                         json={"current_password": PASSWORD}).status_code == 204


# --- Profilbild ----------------------------------------------------------------


def image_file(fmt: str = "PNG", size=(400, 300), mode="RGB") -> io.BytesIO:
    buffer = io.BytesIO()
    Image.new(mode, size, "red").save(buffer, format=fmt)
    buffer.seek(0)
    return buffer


def upload(client, file, name="bild.png"):
    return client.put("/api/account/picture", data={"picture": (file, name)},
                      content_type="multipart/form-data")


@pytest.mark.parametrize("fmt, ext", [("PNG", "png"), ("JPEG", "jpg"), ("WEBP", "webp")])
def test_upload_picture_crops_to_256(client, user, app, fmt, ext):
    response = upload(client, image_file(fmt), f"bild.{ext}")

    assert response.status_code == 200
    url = response.get_json()["user"]["picture_url"]
    assert url.endswith(f".{ext}")
    picture = client.get(url)
    assert picture.status_code == 200
    with Image.open(io.BytesIO(picture.data)) as image:
        assert image.size == (256, 256)
        assert image.format == fmt


def test_replacing_picture_deletes_old_file(client, user, app):
    upload(client, image_file())
    old = get_user("anna").picture
    upload(client, image_file())
    folder = Path(app.config["UPLOAD_FOLDER"]) / "pictures"
    assert not (folder / old).exists()
    assert (folder / get_user("anna").picture).exists()

    client.delete("/api/account/picture")
    assert get_user("anna").picture is None


def test_picture_rejects_other_formats(client, user):
    response = upload(client, image_file("GIF"), "bild.gif")
    assert response.status_code == 400
    assert error_codes(response) == ["invalid_format"]

    response = upload(client, io.BytesIO(b"kein bild"), "bild.png")
    assert error_codes(response) == ["invalid_format"]


def test_picture_max_2_mb(client, user):
    too_big = io.BytesIO(b"0" * (2 * 1024 * 1024 + 1))
    response = upload(client, too_big)
    assert response.status_code == 400
    assert error_codes(response) == ["file_too_large"]
