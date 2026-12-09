from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from sqlalchemy import select

from app.extensions import db
from app.models import User, UserRoleEnum
from app.models.base import utcnow
from app.users import password_matches

from .factories import PASSWORD, login, make_account

REGISTER = {
    "username": "anna",
    "email": "anna@example.org",
    "password": "langes-passwort",
    "password_confirm": "langes-passwort",
    "language": "de",
}


def token_from(mail) -> str:
    return parse_qs(urlparse(mail.link).query)["token"][0]


def error_codes(response) -> list[str]:
    return [e["code"] for e in response.get_json()["errors"]]


def error_fields(response) -> set[str]:
    return {e.get("field") for e in response.get_json()["errors"]}


def get_user(username: str) -> User:
    db.session.expire_all()
    return db.session.scalars(select(User).where(User.username == username)).one()


# --- Registrierung -------------------------------------------------------------


def test_register_creates_unverified_user_and_sends_mail(client, outbox):
    response = client.post("/api/auth/register", json=REGISTER)

    assert response.status_code == 201
    user = get_user("anna")
    assert user.role is UserRoleEnum.USER
    assert user.language == "de"
    assert user.email_verified_at is None
    assert password_matches(user, "langes-passwort")

    assert len(outbox) == 1
    mail = outbox[0]
    assert mail.to == "anna@example.org"
    assert "bestätige" in mail.body  # Sprache beim Auslösen: de
    assert mail.link.startswith("https://juggertube.test/verify-email?token=")
    assert user.email_verification_hash != token_from(mail)  # nur der Hash wird gespeichert


@pytest.mark.parametrize(
    "changes, field",
    [
        ({"username": "an"}, "username"),
        ({"username": "an@na"}, "username"),
        ({"password": "kurz", "password_confirm": "kurz"}, "password"),
        ({"password_confirm": "anderes-passwort"}, "password_confirm"),
        ({"email": "keine-mail"}, "email"),
        ({"language": "fr"}, "language"),
    ],
)
def test_register_validation(client, changes, field):
    response = client.post("/api/auth/register", json={**REGISTER, **changes})
    assert response.status_code == 400
    assert field in error_fields(response)


def test_register_rejects_taken_username_and_email_even_if_deleted(client):
    make_account(username="anna", email="anna@example.org", is_deleted=True)

    response = client.post("/api/auth/register", json=REGISTER)

    assert response.status_code == 409
    assert error_fields(response) == {"username", "email"}


def test_verify_email(client, outbox):
    client.post("/api/auth/register", json=REGISTER)

    response = client.post("/api/auth/verify-email", json={"token": token_from(outbox[0])})

    assert response.status_code == 200
    user = get_user("anna")
    assert user.email_verified_at is not None
    assert user.email_verification_hash is None
    # Token ist nach Verwendung ungültig
    again = client.post("/api/auth/verify-email", json={"token": token_from(outbox[0])})
    assert again.status_code == 400


def test_verify_email_link_expires_after_24_hours(client, outbox):
    client.post("/api/auth/register", json=REGISTER)
    user = get_user("anna")
    assert user.email_verification_expires_at - utcnow() > timedelta(hours=23, minutes=59)
    user.email_verification_expires_at = utcnow() - timedelta(seconds=1)
    db.session.commit()

    response = client.post("/api/auth/verify-email", json={"token": token_from(outbox[0])})

    assert response.status_code == 400
    assert error_codes(response) == ["invalid_token"]


def test_resend_verification_invalidates_old_token(client, outbox):
    client.post("/api/auth/register", json=REGISTER)

    response = client.post("/api/auth/resend-verification",
                           json={"email": "anna@example.org", "language": "en"})

    assert response.status_code == 200
    assert len(outbox) == 2
    assert "Confirm" in outbox[1].subject  # Sprache beim Auslösen: en
    old = client.post("/api/auth/verify-email", json={"token": token_from(outbox[0])})
    assert old.status_code == 400
    new = client.post("/api/auth/verify-email", json={"token": token_from(outbox[1])})
    assert new.status_code == 200


def test_resend_verification_gives_same_answer_without_mail(client, outbox):
    make_account(email="bestaetigt@example.org")  # bereits bestätigt
    for email in ["unbekannt@example.org", "bestaetigt@example.org"]:
        response = client.post("/api/auth/resend-verification",
                               json={"email": email, "language": "de"})
        assert response.status_code == 200
        assert response.get_json() == {"status": "ok"}
    assert outbox == []


# --- Login ---------------------------------------------------------------------


@pytest.mark.parametrize("by", ["username", "email"])
def test_login_with_username_or_email(client, by):
    user = make_account()

    response = client.post("/api/auth/login",
                           json={"login": getattr(user, by), "password": PASSWORD})

    assert response.status_code == 200
    assert response.get_json()["user"]["username"] == user.username
    cookie = client.get_cookie("juggertube_session")
    assert cookie is not None and cookie.http_only
    assert client.get("/api/auth/me").get_json()["user"]["id"] == user.id


def test_login_unknown_user_or_wrong_password(client):
    user = make_account()
    unknown = client.post("/api/auth/login", json={"login": "niemand", "password": PASSWORD})
    wrong = login(client, user, "falsches-passwort")

    assert unknown.status_code == wrong.status_code == 401
    assert error_codes(unknown) == error_codes(wrong) == ["invalid_credentials"]
    assert get_user(user.username).failed_login_attempts == 1


def test_login_requires_verified_email(client):
    user = make_account(verified=False)
    response = login(client, user)
    assert response.status_code == 403
    assert error_codes(response) == ["email_not_verified"]


def test_login_deleted_account_fails(client):
    user = make_account(is_deleted=True)
    assert login(client, user).status_code == 401


def test_lock_after_five_failed_attempts(client):
    user = make_account()
    for _ in range(4):
        assert login(client, user, "falsch-falsch").status_code == 401

    fifth = login(client, user, "falsch-falsch")

    assert fifth.status_code == 403
    error = fifth.get_json()["errors"][0]
    assert error["code"] == "account_locked"
    stored = get_user(user.username)
    assert stored.failed_login_attempts == 0
    # MySQL speichert Sekunden (gerundet), daher 1 s Toleranz
    assert timedelta(hours=1, minutes=59) < stored.locked_until - utcnow() <= timedelta(hours=2, seconds=1)
    assert error["locked_until"] == stored.locked_until.isoformat() + "Z"

    # auch mit richtigem Passwort gesperrt
    assert error_codes(login(client, user)) == ["account_locked"]


def test_login_possible_after_lock_expired_and_resets_counter(client):
    user = make_account(locked_until=utcnow() - timedelta(minutes=1), failed_login_attempts=3)

    assert login(client, user).status_code == 200
    stored = get_user(user.username)
    assert stored.failed_login_attempts == 0
    assert stored.locked_until is None


def test_logout_ends_session(client):
    user = make_account()
    login(client, user)

    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").get_json() == {"user": None}


def test_expired_session_is_ignored(client):
    from app.models import UserSession

    user = make_account()
    login(client, user)
    session = db.session.scalars(select(UserSession)).one()
    session.expires_at = utcnow() - timedelta(seconds=1)
    db.session.commit()

    assert client.get("/api/auth/me").get_json() == {"user": None}


# --- Passwort zurücksetzen -----------------------------------------------------


def test_password_reset_flow(client, outbox):
    user = make_account(email="anna@example.org", language="de")

    response = client.post("/api/auth/password-reset",
                           json={"email": "anna@example.org", "language": "en"})
    assert response.status_code == 200
    assert len(outbox) == 1
    assert "Reset" in outbox[0].subject  # Sprache beim Auslösen
    assert outbox[0].link.startswith("https://juggertube.test/reset-password?token=")
    stored = get_user(user.username)
    assert timedelta(minutes=59) < stored.password_reset_expires_at - utcnow() <= timedelta(hours=1, seconds=1)

    confirm = client.post("/api/auth/password-reset/confirm", json={
        "token": token_from(outbox[0]),
        "password": "neues-passwort-1",
        "password_confirm": "neues-passwort-1",
    })

    assert confirm.status_code == 200
    stored = get_user(user.username)
    assert stored.password_reset_hash is None
    assert stored.password_reset_expires_at is None
    assert login(client, stored, "neues-passwort-1").status_code == 200


@pytest.mark.parametrize(
    "account",
    [None, {"verified": False}, {"is_deleted": True}],
    ids=["unknown", "unverified", "deleted"],
)
def test_password_reset_same_answer_without_mail(client, outbox, account):
    if account is not None:
        make_account(email="anna@example.org", **account)

    response = client.post("/api/auth/password-reset",
                           json={"email": "anna@example.org", "language": "de"})

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}
    assert outbox == []


def test_password_reset_link_expires(client, outbox):
    user = make_account(email="anna@example.org")
    client.post("/api/auth/password-reset", json={"email": "anna@example.org", "language": "de"})
    stored = get_user(user.username)
    stored.password_reset_expires_at = utcnow() - timedelta(seconds=1)
    db.session.commit()

    response = client.post("/api/auth/password-reset/confirm", json={
        "token": token_from(outbox[0]),
        "password": "neues-passwort-1",
        "password_confirm": "neues-passwort-1",
    })

    assert response.status_code == 400
    assert error_codes(response) == ["invalid_token"]
