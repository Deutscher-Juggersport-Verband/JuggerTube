import csv
import io
import zipfile
from datetime import date

import pytest

from app.csv_export import TABLES
from app.extensions import db
from app.models import UserRoleEnum, VideoCategoriesEnum, VideoStatusEnum

from .factories import (
    login,
    make_account,
    make_api_key,
    make_channel,
    make_team,
    make_tournament,
    make_video,
)

TABLE_FILES = {"videos.csv", "tournaments.csv", "teams.csv", "channels.csv", "users.csv", "api_keys.csv"}


@pytest.fixture
def admin(client):
    user = make_account(role=UserRoleEnum.ADMIN, username="export-admin")
    login(client, user)
    return user


def read_zip(response) -> dict[str, list[dict[str, str]]]:
    assert response.status_code == 200, response.get_data(as_text=True)
    with zipfile.ZipFile(io.BytesIO(response.data)) as zf:
        assert set(zf.namelist()) == TABLE_FILES
        result = {}
        for name in zf.namelist():
            raw = zf.read(name)
            assert raw.startswith("﻿".encode())  # BOM für Excel
            result[name.removesuffix(".csv")] = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
        return result


@pytest.mark.parametrize("role", [None, UserRoleEnum.USER, UserRoleEnum.MODERATOR])
def test_export_requires_admin(client, role):
    if role:
        login(client, make_account(role=role))
    assert client.get("/api/admin/export").status_code == (403 if role else 401)


def test_export_is_zip_download_with_date(client, admin):
    response = client.get("/api/admin/export")
    assert response.status_code == 200
    assert response.mimetype == "application/zip"
    assert response.headers["Content-Disposition"].startswith('attachment; filename="juggertube-export-')
    assert response.headers["Cache-Control"] == "no-store"
    tables = read_zip(response)
    assert [u["username"] for u in tables["users"]] == ["export-admin"]
    assert tables["videos"] == []


def test_export_contains_all_rows_with_readable_values(client, admin):
    channel = make_channel(name="Jugger TV")
    dm = make_tournament(name="DM", start_date=date(2025, 6, 14), aliases=["Deutsche Meisterschaft", 'Zitat "DM"'])
    pink = make_team(name="Pink Pain", aliases=["PP"])
    rigor = make_team(name="Rigor Mortis, Berlin")  # Komma im Wert
    make_team(name="Aufgelöst", is_deleted=True)
    make_video(name="Finale", category=VideoCategoriesEnum.MATCH, status=VideoStatusEnum.APPROVED,
               channel=channel, tournament=dm, team_one=pink, team_two=rigor, uploader=admin,
               comment="Zeile 1\nZeile 2", upload_date=date(2025, 6, 20))
    make_video(name="Ohne Turnier", status=VideoStatusEnum.PENDING, is_deleted=True)
    db.session.commit()

    tables = read_zip(client.get("/api/admin/export"))

    videos = {v["name"]: v for v in tables["videos"]}
    finale = videos["Finale"]
    assert finale["category"] == "match"
    assert finale["status"] == "approved"
    assert finale["upload_date"] == "2025-06-20"
    assert finale["channel_name"] == "Jugger TV"
    assert finale["tournament_name"] == "DM"
    assert finale["team_one_name"] == "Pink Pain"
    assert finale["team_two_name"] == "Rigor Mortis, Berlin"
    assert finale["comment"] == "Zeile 1\nZeile 2"
    assert finale["uploader_id"] == str(admin.id)
    assert finale["is_deleted"] == "false"
    assert finale["date_of_recording"] == ""
    assert videos["Ohne Turnier"]["is_deleted"] == "true"  # gelöschte Einträge gehören dazu
    assert videos["Ohne Turnier"]["tournament_name"] == ""

    tournaments = tables["tournaments"]
    assert tournaments[0]["aliases"] == '["Deutsche Meisterschaft", "Zitat \\"DM\\""]'
    assert {t["name"]: t["is_deleted"] for t in tables["teams"]} == {
        "Pink Pain": "false", "Rigor Mortis, Berlin": "false", "Aufgelöst": "true",
    }


def test_export_leaves_out_secrets(client, admin):
    user = make_account(username="geheim")
    key, api_key = make_api_key(user, name="Scraper")
    db.session.commit()
    db.session.refresh(user)

    response = client.get("/api/admin/export")
    tables = read_zip(response)

    users = {u["username"]: u for u in tables["users"]}
    assert set(users["geheim"]) == set(TABLES["users"][1])
    assert users["geheim"]["email"] == user.email
    assert tables["api_keys"][0]["name"] == "Scraper"
    assert tables["api_keys"][0]["user_id"] == str(user.id)

    everything = b"".join(zipfile.ZipFile(io.BytesIO(response.data)).read(n) for n in TABLE_FILES)
    for secret in (user.password_hash, api_key.key_hash, key):
        assert secret.encode() not in everything
    for columns in (cols for _, cols in TABLES.values()):
        assert not any("hash" in c or "password" in c or "token" in c for c in columns)
