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
