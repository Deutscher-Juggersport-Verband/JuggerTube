from flask import url_for

from ..models import User


def user_json(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "pending_email": user.pending_email,
        "name": user.name,
        "picture_url": url_for("api.picture", filename=user.picture) if user.picture else None,
        "role": user.role.value,
        "language": user.language,
    }


def admin_user_json(user: User) -> dict:
    """Nutzerverwaltung und gelöschte Konten (nur ADMIN)."""
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "name": user.name,
        "role": user.role.value,
        "verified": user.email_verified_at is not None,
        "created_at": datetime_json(user.created_at),
        "is_deleted": user.is_deleted,
        "api_key_count": len(user.api_keys),
    }


def api_key_json(api_key) -> dict:
    """Ohne Hash; der Key selbst wird nur bei der Erzeugung zurückgegeben."""
    return {
        "id": api_key.id,
        "name": api_key.name,
        "auto_approve": api_key.auto_approve,
        "created_at": datetime_json(api_key.created_at),
        "last_used_at": datetime_json(api_key.last_used_at),
        "revoked_at": datetime_json(api_key.revoked_at),
    }


def date_json(value) -> str | None:
    return value.isoformat() if value else None


def datetime_json(value) -> str | None:
    return value.isoformat() + "Z" if value else None


def tournament_json(t, aliases: bool = False) -> dict:
    """aliases: nur für Auswahllisten und Verwaltung, nicht in öffentlichen Videodaten."""
    data = {
        "id": t.id,
        "name": t.name,
        "city": t.city,
        "start_date": date_json(t.start_date),
        "end_date": date_json(t.end_date),
        "jtr_link": t.jtr_link,
        "is_deleted": t.is_deleted,
    }
    if aliases:
        data["aliases"] = list(t.aliases or [])
    return data


def team_json(t, aliases: bool = False) -> dict:
    data = {"id": t.id, "name": t.name, "city": t.city, "is_deleted": t.is_deleted}
    if aliases:
        data["aliases"] = list(t.aliases or [])
    return data


def channel_json(c) -> dict:
    return {"id": c.id, "name": c.name, "channel_link": c.channel_link, "auto_import": c.auto_import,
            "is_deleted": c.is_deleted}


def user_ref(user) -> dict | None:
    return {"id": user.id, "username": user.username} if user else None


def video_json(video, internal: bool = False, own: bool = False) -> dict:
    """internal: Felder nur für MODERATOR/ADMIN (seiten.md); own: Status für eigene Einreichungen."""
    data = {
        "id": video.id,
        "name": video.name,
        "category": video.category.value,
        "video_link": video.video_link,
        "upload_date": date_json(video.upload_date),
        "date_of_recording": date_json(video.date_of_recording),
        "comment": video.comment,
        "game_system": video.game_system.value if video.game_system else None,
        "weapon_type": video.weapon_type.value if video.weapon_type else None,
        "topic": video.topic,
        "guests": video.guests,
        "channel": channel_json(video.channel),
        "tournament": tournament_json(video.tournament) if video.tournament else None,
        "team_one": team_json(video.team_one) if video.team_one else None,
        "team_two": team_json(video.team_two) if video.team_two else None,
    }
    if internal or own:
        data["status"] = video.status.value
    if internal:
        data.update(
            uploader=user_ref(video.uploader),
            reviewed_by=user_ref(video.reviewed_by),
            reviewed_at=datetime_json(video.reviewed_at),
            created_at=datetime_json(video.created_at),
        )
    return data
