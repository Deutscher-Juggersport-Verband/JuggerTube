"""CSV-Export der Datenbank als ZIP (ADMIN): eine CSV pro Tabelle, gelöschte Einträge inklusive.

Spalten werden ausdrücklich aufgezählt, damit neue (womöglich geheime) Spalten nicht
unbemerkt im Export landen. Nicht exportiert werden Passwort-, Token- und Key-Hashes,
Sessions sowie interne Felder für Login-Sperren.

Format: UTF-8 mit BOM (Excel erkennt so die Kodierung), Komma als Trennzeichen,
Datum/Zeit nach ISO 8601 in UTC, Wahrheitswerte als true/false, Aliase als JSON-Liste.
"""

from __future__ import annotations

import csv
import io
import json
import zipfile
from datetime import date, datetime
from enum import Enum

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from .extensions import db
from .models import ApiKey, Channel, Team, Tournament, User, Video

TIMESTAMPS = ["is_deleted", "created_at", "updated_at"]

TABLES: dict[str, tuple[type, list[str]]] = {
    "videos": (Video, [
        "id", "name", "category", "status", "video_link", "upload_date", "date_of_recording",
        "channel_id", "channel_name", "tournament_id", "tournament_name",
        "team_one_id", "team_one_name", "team_two_id", "team_two_name",
        "game_system", "weapon_type", "topic", "guests", "comment",
        "uploader_id", "reviewed_by_id", "reviewed_at", *TIMESTAMPS,
    ]),
    "tournaments": (Tournament, [
        "id", "name", "city", "start_date", "end_date", "jtr_link", "aliases", *TIMESTAMPS,
    ]),
    "teams": (Team, ["id", "name", "city", "aliases", *TIMESTAMPS]),
    "channels": (Channel, ["id", "name", "channel_link", *TIMESTAMPS]),
    "users": (User, [
        "id", "username", "email", "pending_email", "name", "role", "language",
        "email_verified_at", *TIMESTAMPS,
    ]),
    "api_keys": (ApiKey, [
        "id", "user_id", "name", "auto_approve", "created_at", "last_used_at", "revoked_at",
    ]),
}

# Lesbare Namen der verknüpften Einträge (zusätzlich zu den IDs)
VIDEO_NAMES = {
    "channel_name": "channel",
    "tournament_name": "tournament",
    "team_one_name": "team_one",
    "team_two_name": "team_two",
}


def cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, Enum):
        return str(value.value)
    if isinstance(value, datetime):
        return value.isoformat(timespec="seconds")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, list):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def value_of(obj, column: str):
    if isinstance(obj, Video) and column in VIDEO_NAMES:
        related = getattr(obj, VIDEO_NAMES[column])
        return related.name if related is not None else None
    return getattr(obj, column)


def table_csv(model: type, columns: list[str]) -> bytes:
    query = select(model).order_by(model.id)
    if model is Video:
        query = query.options(*(selectinload(getattr(Video, rel)) for rel in VIDEO_NAMES.values()))
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(columns)
    for obj in db.session.scalars(query):
        writer.writerow([cell(value_of(obj, column)) for column in columns])
    return ("﻿" + buffer.getvalue()).encode("utf-8")


def export_zip() -> bytes:
    """ZIP mit <tabelle>.csv für alle Tabellen aus TABLES."""
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, (model, columns) in TABLES.items():
            zf.writestr(f"{name}.csv", table_csv(model, columns))
    return archive.getvalue()
