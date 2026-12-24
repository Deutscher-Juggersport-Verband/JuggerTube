"""Massenimport (api.md): nur mit API-Key von MODERATOR/ADMIN.

- insgesamt maximal 500 Einträge, sonst 400 und nichts wird importiert
- Verarbeitung: Kanäle, Teams, Turniere, dann Videos; Teilimport (gültige Einträge werden gespeichert)
- Duplikate (gleiches Merkmal wie ein nicht gelöschter Eintrag) werden übersprungen und bleiben
  Verweisziel; Videos verweisen über channel_link, Teamnamen und Turnier (name + start_date)
- Videos: PENDING, mit auto_approve-Key APPROVED (reviewed_by = Besitzer des Keys)
- Matches ohne date_of_recording erhalten das start_date ihres Turniers
"""

from collections.abc import Callable
from datetime import date

from flask import jsonify, request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..aliases import tournament_alias_conflicts
from ..auth import current_api_key, current_user, has_role
from ..errors import ApiError
from ..extensions import db
from ..models import Channel, Team, Tournament, Video, VideoCategoriesEnum, VideoStatusEnum
from ..models.base import utcnow
from ..openapi import doc
from ..schemas import ValidationFailed, apply_video_data, validate, validate_video
from ..schemas.docs import ErrorResponse, ImportBody, ImportResponse
from ..schemas.entities import ChannelInput, TeamInput, TournamentInput
from ..schemas.video import _parse_category, allowed_fields
from . import api

MAX_ENTRIES = 500
KINDS = ("channels", "teams", "tournaments", "videos")

# Video-Feld mit ID -> Feld im Import (Merkmal)
REFERENCE_FIELDS = {
    "channel_id": "channel_link",
    "tournament_id": "tournament",
    "team_one_id": "team_one",
    "team_two_id": "team_two",
}


def find_active(model, **values):
    query = select(model).where(model.is_deleted.is_(False))
    for field, value in values.items():
        query = query.where(getattr(model, field) == value)
    return db.session.scalars(query).first()


def error(index: int, errors: list[dict]) -> dict:
    return {"index": index, "result": "error", "errors": errors}


def import_entity(index: int, item, schema, model, key_fields: tuple[str, ...],
                  check: Callable[[object], list[dict]] | None = None) -> dict:
    if not isinstance(item, dict):
        return error(index, [{"code": "invalid_entry", "message": "Entry must be an object"}])
    try:
        data = validate(schema, item)
    except ValidationFailed as exc:
        return error(index, exc.errors)
    existing = find_active(model, **{f: getattr(data, f) for f in key_fields})
    if existing is not None:
        return {"index": index, "result": "skipped", "id": existing.id}
    obj = model(**data.model_dump())
    if check and (errors := check(obj)):
        return error(index, errors)
    return create(index, lambda: obj)


def create(index: int, build: Callable[[], object]) -> dict:
    """Eintrag in einem Savepoint anlegen, damit ein Fehler den Rest nicht abbricht."""
    try:
        with db.session.begin_nested():
            obj = build()
            db.session.add(obj)
            db.session.flush()
    except IntegrityError:
        return error(index, [{"code": "taken", "message": "Entry already exists"}])
    return {"index": index, "result": "created", "id": obj.id}


def resolve_references(item: dict) -> tuple[dict, list[dict]]:
    """Merkmale (channel_link, team_one, team_two, tournament) in IDs übersetzen."""
    payload = {k: v for k, v in item.items() if k not in REFERENCE_FIELDS and k not in REFERENCE_FIELDS.values()}
    errors: list[dict] = []
    category = _parse_category(item.get("category"))
    allowed = allowed_fields(category) | {"channel_id"} if category else set(REFERENCE_FIELDS)

    def not_found(field: str) -> None:
        errors.append({"field": field, "code": "not_found", "message": "Entry does not exist"})

    if (link := item.get("channel_link")) not in (None, ""):
        channel = find_active(Channel, channel_link=link) if isinstance(link, str) else None
        payload["channel_id"] = channel.id if channel else None
        if channel is None:
            not_found("channel_link")

    for id_field, field in (("team_one_id", "team_one"), ("team_two_id", "team_two")):
        name = item.get(field)
        if id_field not in allowed or name in (None, ""):
            continue
        team = find_active(Team, name=name) if isinstance(name, str) else None
        payload[id_field] = team.id if team else None
        if team is None:
            not_found(field)

    ref = item.get("tournament")
    if "tournament_id" in allowed and ref not in (None, ""):
        tournament = None
        if isinstance(ref, dict) and isinstance(ref.get("name"), str):
            try:
                start = date.fromisoformat(str(ref.get("start_date")))
                tournament = find_active(Tournament, name=ref["name"], start_date=start)
            except ValueError:
                tournament = None
        payload["tournament_id"] = tournament.id if tournament else None
        if tournament is None:
            not_found("tournament")
    return payload, errors


def import_video(index: int, item, auto_approve: bool) -> dict:
    if not isinstance(item, dict):
        return error(index, [{"code": "invalid_entry", "message": "Entry must be an object"}])
    payload, errors = resolve_references(item)
    try:
        data = validate_video(payload)
    except ValidationFailed as exc:
        reported = {e["field"] for e in errors}
        for err in exc.errors:
            field = REFERENCE_FIELDS.get(err.get("field"), err.get("field"))
            if field not in reported:  # Verweis bereits als not_found gemeldet
                errors.append({**err, "field": field})
        data = None
    if errors:
        return error(index, errors)

    existing = find_active(Video, video_link=data.video_link)
    if existing is not None:
        return {"index": index, "result": "skipped", "id": existing.id}

    owner = current_user()

    def build() -> Video:
        video = apply_video_data(Video(), data)
        if video.category is VideoCategoriesEnum.MATCH and video.date_of_recording is None:
            video.date_of_recording = db.session.get(Tournament, video.tournament_id).start_date
        video.uploader = owner
        if auto_approve:
            video.status = VideoStatusEnum.APPROVED
            video.reviewed_by = owner
            video.reviewed_at = utcnow()
        else:
            video.status = VideoStatusEnum.PENDING
        return video

    return create(index, build)


@api.post("/import")
@doc("Import", json=ImportBody, resp={200: ImportResponse, 401: ErrorResponse, 403: ErrorResponse})
def bulk_import():
    """Massenimport; Ergebnis pro Eintrag (created, skipped, error) über die Position in der Liste."""
    api_key = current_api_key()
    if api_key is None:
        raise ApiError(401, "api_key_required", "This endpoint requires an API key")
    if not has_role(current_user(), "moderator"):
        raise ApiError(403, "forbidden", "Insufficient role")

    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ApiError(400, "invalid_body", "Body must be a JSON object")
    lists = {}
    for kind in KINDS:
        value = body.get(kind, [])
        if not isinstance(value, list):
            raise ApiError(400, "invalid_body", f"{kind} must be a list", field=kind)
        lists[kind] = value
    total = sum(len(v) for v in lists.values())
    if total > MAX_ENTRIES:
        raise ApiError(400, "too_many_entries", f"At most {MAX_ENTRIES} entries per request",
                       ctx={"max": MAX_ENTRIES, "count": total})

    results = {
        "channels": [import_entity(i, x, ChannelInput, Channel, ("channel_link",))
                     for i, x in enumerate(lists["channels"])],
        "teams": [import_entity(i, x, TeamInput, Team, ("name",))
                  for i, x in enumerate(lists["teams"])],
        "tournaments": [import_entity(i, x, TournamentInput, Tournament, ("name", "start_date"),
                                      check=tournament_alias_conflicts)
                        for i, x in enumerate(lists["tournaments"])],
    }
    results["videos"] = [import_video(i, x, api_key.auto_approve) for i, x in enumerate(lists["videos"])]
    db.session.commit()

    summary = {"created": 0, "skipped": 0, "error": 0}
    for entries in results.values():
        for entry in entries:
            summary[entry["result"]] += 1
    return jsonify(**results, summary=summary)
