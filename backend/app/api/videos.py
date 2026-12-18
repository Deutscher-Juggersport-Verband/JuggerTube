"""Videos: Liste und Detail (alle), einreichen (alle), bearbeiten/löschen/freigeben (MODERATOR, ADMIN),
eigene Einreichungen."""

from flask import jsonify, request
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from ..auth import current_user, has_role, login_required, moderator_required
from ..errors import ApiError
from ..extensions import db
from ..models import Channel, Team, Tournament, Video, VideoCategoriesEnum, VideoStatusEnum
from ..models.base import utcnow
from ..schemas import ValidationFailed, apply_video_data, validate_video, validate_video_update
from ..users import json_body
from ..openapi import doc
from ..schemas.docs import PageQuery, ReviewQuery, VideoListQuery
from ..schemas.video import VideoInput
from . import api
from .entities import raise_on_conflicts
from .pagination import paginate
from .serializers import video_json

REFERENCES = {
    "channel_id": Channel,
    "tournament_id": Tournament,
    "team_one_id": Team,
    "team_two_id": Team,
}

# Erlaubte Statuswechsel (seiten.md, Pending- und Declined-Übersicht)
TRANSITIONS = {
    (VideoStatusEnum.PENDING, VideoStatusEnum.APPROVED),
    (VideoStatusEnum.PENDING, VideoStatusEnum.DECLINED),
    (VideoStatusEnum.DECLINED, VideoStatusEnum.APPROVED),
}


def check_references(data, previous: Video | None = None) -> None:
    """Verknüpfte Einträge müssen existieren und nicht gelöscht sein.

    Beim Bearbeiten gilt das nur für geänderte Verweise; ein unveränderter Verweis auf einen
    inzwischen gelöschten Eintrag bleibt erlaubt.
    """
    errors = []
    for field, model in REFERENCES.items():
        value = getattr(data, field)
        if value is None or (previous is not None and getattr(previous, field) == value):
            continue
        obj = db.session.get(model, value)
        if obj is None or obj.is_deleted:
            errors.append({"field": field, "code": "not_found", "message": "Entry does not exist"})
    if errors:
        raise ValidationFailed(errors)


def is_moderator() -> bool:
    return has_role(current_user(), "moderator")


def get_video_or_404(video_id: int, visible_for_all: bool = False) -> Video:
    video = db.session.get(Video, video_id)
    if video is None or video.is_deleted:
        raise ApiError(404, "not_found", "Video not found")
    if visible_for_all and video.status is not VideoStatusEnum.APPROVED and not is_moderator():
        raise ApiError(404, "not_found", "Video not found")
    return video


# Sortierung der Startseite (seiten.md); id als stabiler Gleichstand-Brecher
SORTS = {
    "name_asc": [Video.name.asc()],
    "name_desc": [Video.name.desc()],
    "recorded_desc": [Video.date_of_recording.is_(None), Video.date_of_recording.desc()],
    "recorded_asc": [Video.date_of_recording.is_(None), Video.date_of_recording.asc()],
    "uploaded_desc": [Video.upload_date.desc()],
    "created_desc": [Video.created_at.desc()],
}
DEFAULT_SORT = "created_desc"


def text_param(name: str) -> str | None:
    value = request.args.get(name, "").strip()
    return value or None


@api.get("/videos")
@doc("Videos", query=VideoListQuery)
def list_videos():
    """Startseite: nur freigegebene, nicht gelöschte Videos (für alle Rollen gleich).

    Filter (UND-verknüpft, Groß-/Kleinschreibung egal): name, team (team_one oder team_two),
    tournament, category sowie die IDs channel_id, team_id (team_one oder team_two) und
    tournament_id. Gelöschte Teams/Turniere werden von der Suche gefunden.
    """
    query = select(Video).where(Video.is_deleted.is_(False), Video.status == VideoStatusEnum.APPROVED)
    errors = []

    def id_param(name: str) -> int | None:
        value = text_param(name)
        if value is None:
            return None
        if value.isdigit():
            return int(value)
        errors.append({"field": name, "code": "int_parsing", "message": "Invalid id"})
        return None

    if name := text_param("name"):
        query = query.where(Video.name.icontains(name, autoescape=True))
    if team := text_param("team"):
        matches = Team.name.icontains(team, autoescape=True)
        query = query.where(Video.team_one.has(matches) | Video.team_two.has(matches))
    if tournament := text_param("tournament"):
        query = query.where(Video.tournament.has(Tournament.name.icontains(tournament, autoescape=True)))
    if category := text_param("category"):
        try:
            query = query.where(Video.category == VideoCategoriesEnum(category))
        except ValueError:
            errors.append({"field": "category", "code": "enum", "message": "Unknown category"})
    if (channel_id := id_param("channel_id")) is not None:
        query = query.where(Video.channel_id == channel_id)
    if (team_id := id_param("team_id")) is not None:
        query = query.where((Video.team_one_id == team_id) | (Video.team_two_id == team_id))
    if (tournament_id := id_param("tournament_id")) is not None:
        query = query.where(Video.tournament_id == tournament_id)
    sort = text_param("sort") or DEFAULT_SORT
    if sort not in SORTS:
        errors.append({"field": "sort", "code": "enum", "message": "Unknown sort order"})
    if errors:
        raise ValidationFailed(errors)

    query = query.order_by(*SORTS[sort], Video.id.desc()).options(
        selectinload(Video.channel),
        selectinload(Video.tournament),
        selectinload(Video.team_one),
        selectinload(Video.team_two),
    )
    return jsonify(paginate(query, video_json))


@api.post("/videos")
@doc("Videos", json=VideoInput)
def submit_video():
    """Gast/USER -> PENDING; MODERATOR/ADMIN -> APPROVED mit reviewed_by/reviewed_at."""
    data = validate_video(json_body())
    check_references(data)

    user = current_user()
    video = apply_video_data(Video(), data)
    video.uploader = user
    if is_moderator():
        video.status = VideoStatusEnum.APPROVED
        video.reviewed_by = user
        video.reviewed_at = utcnow()
    else:
        video.status = VideoStatusEnum.PENDING
    raise_on_conflicts(video)
    db.session.add(video)
    db.session.commit()
    return jsonify(video=video_json(video, internal=is_moderator(), own=True)), 201


@api.get("/videos/<int:video_id>")
@doc("Videos")
def get_video(video_id: int):
    """Gast/USER: nur freigegebene Videos; MODERATOR/ADMIN: alle nicht gelöschten inkl. interner Felder."""
    video = get_video_or_404(video_id, visible_for_all=True)
    return jsonify(video=video_json(video, internal=is_moderator()))


@api.put("/videos/<int:video_id>")
@doc("Videos", json=VideoInput)
@moderator_required
def update_video(video_id: int):
    """Bearbeiten ändert den Status nicht; bei Kategoriewechsel werden nicht erlaubte Felder geleert."""
    video = get_video_or_404(video_id)
    data = validate_video_update(video, json_body())
    check_references(data, previous=video)
    apply_video_data(video, data)
    raise_on_conflicts(video)
    db.session.commit()
    return jsonify(video=video_json(video, internal=True))


@api.delete("/videos/<int:video_id>")
@doc("Videos")
@moderator_required
def delete_video(video_id: int):
    get_video_or_404(video_id).is_deleted = True
    db.session.commit()
    return "", 204


def _review(video_id: int, status: VideoStatusEnum):
    video = get_video_or_404(video_id)
    if (video.status, status) not in TRANSITIONS:
        raise ApiError(409, "invalid_status", f"Video is {video.status.value}")
    video.status = status
    video.reviewed_by = current_user()
    video.reviewed_at = utcnow()
    db.session.commit()
    return jsonify(video=video_json(video, internal=True))


@api.post("/videos/<int:video_id>/approve")
@doc("Videos")
@moderator_required
def approve_video(video_id: int):
    return _review(video_id, VideoStatusEnum.APPROVED)


@api.post("/videos/<int:video_id>/decline")
@doc("Videos")
@moderator_required
def decline_video(video_id: int):
    return _review(video_id, VideoStatusEnum.DECLINED)


@api.get("/videos/links")
@doc("Videos")
@moderator_required
def video_links():
    """video_link aller nicht gelöschten Videos (alle Status), ohne Paginierung; für die Importer."""
    links = db.session.scalars(
        select(Video.video_link).where(Video.is_deleted.is_(False)).order_by(Video.id)
    ).all()
    return jsonify(items=links)


@api.get("/videos/review")
@doc("Videos", query=ReviewQuery)
@moderator_required
def review_list():
    """?status=pending (älteste Einreichung zuerst) oder ?status=declined (zuletzt abgelehnt zuerst)."""
    status = request.args.get("status", "pending")
    if status not in ("pending", "declined"):
        raise ValidationFailed([{"field": "status", "code": "value_error",
                                 "message": "status must be pending or declined"}])
    query = select(Video).where(Video.is_deleted.is_(False), Video.status == VideoStatusEnum(status))
    if status == "pending":
        query = query.order_by(Video.created_at, Video.id)
    else:
        query = query.order_by(Video.reviewed_at.desc(), Video.id.desc())
    return jsonify(paginate(query, lambda v: video_json(v, internal=True)))


@api.get("/account/videos")
@doc("Konto", query=PageQuery, key=False)
@login_required
def own_videos():
    """Eigene Einreichungen mit Status (Kontoseite), neueste zuerst."""
    query = (
        select(Video)
        .where(Video.uploader_id == current_user().id, Video.is_deleted.is_(False))
        .order_by(Video.created_at.desc(), Video.id.desc())
    )
    return jsonify(paginate(query, lambda v: video_json(v, own=True)))
