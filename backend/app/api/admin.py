"""ADMIN: Nutzerverwaltung (Rollen, Konten löschen), gelöschte Einträge (anzeigen, wiederherstellen)
und CSV-Export der Datenbank."""

from flask import Response, jsonify
from sqlalchemy import select

from ..auth import admin_required, current_user, end_all_sessions
from ..errors import ApiError
from ..csv_export import export_zip
from ..extensions import db
from ..models import Channel, Team, Tournament, User, UserRoleEnum, Video
from ..models.base import utcnow
from ..schemas import validate
from ..schemas.common import InputModel
from ..users import active_admin_count, json_body
from ..openapi import doc
from ..schemas.docs import PageQuery, RoleBody
from . import api
from .entities import raise_on_conflicts
from .pagination import paginate
from .serializers import admin_user_json, channel_json, team_json, tournament_json, video_json


class RoleInput(InputModel):
    role: UserRoleEnum


# --- Nutzerverwaltung -------------------------------------------------------------


@api.get("/admin/users")
@doc("Administration", query=PageQuery, key=False)
@admin_required
def list_users():
    """Alle nicht gelöschten Konten (auch unbestätigte), sortiert nach username."""
    query = select(User).where(User.is_deleted.is_(False)).order_by(User.username)
    return jsonify(paginate(query, admin_user_json))


@api.put("/admin/users/<int:user_id>/role")
@doc("Administration", json=RoleBody, key=False)
@admin_required
def change_role(user_id: int):
    """Regeln (rollen-und-rechte.md): einem anderen ADMIN die Rolle nicht entziehen;
    sich selbst nur, wenn danach noch ein anderer ADMIN existiert."""
    role = validate(RoleInput, json_body()).role
    user = db.session.get(User, user_id)
    if user is None or user.is_deleted:
        raise ApiError(404, "not_found", "User not found")

    if user.role is UserRoleEnum.ADMIN and role is not UserRoleEnum.ADMIN:
        if user.id != current_user().id:
            raise ApiError(403, "admin_protected", "The role of another admin cannot be changed")
        if active_admin_count() <= 1:
            raise ApiError(409, "last_admin", "There must be at least one admin")

    user.role = role
    db.session.commit()
    return jsonify(user=admin_user_json(user))


@api.delete("/admin/users/<int:user_id>")
@doc("Administration", key=False)
@admin_required
def delete_user(user_id: int):
    """Soft Delete wie beim Selbstlöschen: Sessions enden, API-Keys greifen nicht mehr,
    username/email bleiben belegt, eingereichte Videos bleiben. Wiederherstellen über
    „Gelöschte Einträge“. Andere ADMINs sind geschützt; das eigene Konto wird auf der
    Kontoseite (mit Passwort) gelöscht."""
    user = db.session.get(User, user_id)
    if user is None or user.is_deleted:
        raise ApiError(404, "not_found", "User not found")
    if user.id == current_user().id:
        raise ApiError(403, "own_account", "Delete your own account on the account page")
    if user.role is UserRoleEnum.ADMIN:
        raise ApiError(403, "admin_protected", "Another admin cannot be deleted")

    user.is_deleted = True
    end_all_sessions(user)
    db.session.commit()
    return "", 204


# --- Gelöschte Einträge -----------------------------------------------------------

DELETED = {
    "tournaments": (Tournament, lambda t: tournament_json(t, aliases=True)),
    "teams": (Team, lambda t: team_json(t, aliases=True)),
    "channels": (Channel, channel_json),
    "videos": (Video, lambda v: video_json(v, internal=True)),
    "users": (User, admin_user_json),
}


def deleted_config(kind: str):
    if kind not in DELETED:
        raise ApiError(404, "not_found", "Unknown type")
    return DELETED[kind]


@api.get("/admin/deleted/<kind>")
@doc("Administration", query=PageQuery, key=False)
@admin_required
def list_deleted(kind: str):
    """Gelöschte Einträge einer Art; zuletzt geändert (= gelöscht) zuerst."""
    model, serialize = deleted_config(kind)
    query = select(model).where(model.is_deleted.is_(True)).order_by(
        model.updated_at.desc(), model.id.desc()
    )
    return jsonify(paginate(query, serialize))


@api.post("/admin/deleted/<kind>/<int:item_id>/restore")
@doc("Administration", key=False)
@admin_required
def restore(kind: str, item_id: int):
    """Wiederherstellen; Tournament/Team/Channel/Video nur, wenn die eindeutigen Werte frei sind
    (sonst 409 mit Feld). Nutzerkonten: keine Prüfung nötig (username/email bleiben belegt).
    Videos behalten Status und Verweise, auch auf gelöschte Einträge."""
    model, serialize = deleted_config(kind)
    obj = db.session.get(model, item_id)
    if obj is None or not obj.is_deleted:
        raise ApiError(404, "not_found", "Deleted entry not found")
    if model is not User:
        raise_on_conflicts(obj)
    obj.is_deleted = False
    db.session.commit()
    return jsonify(item=serialize(obj))


# --- CSV-Export -------------------------------------------------------------------


@api.get("/admin/export")
@doc("Administration", key=False)
@admin_required
def export_csv():
    """ZIP mit einer CSV pro Tabelle (Videos, Turniere, Teams, Kanäle, Nutzer, API-Keys),
    gelöschte Einträge inklusive; ohne Passwort-, Token- und Key-Hashes (csv_export.py)."""
    filename = f"juggertube-export-{utcnow():%Y-%m-%d}.zip"
    return Response(
        export_zip(),
        mimetype="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"',
                 "Cache-Control": "no-store"},
    )
