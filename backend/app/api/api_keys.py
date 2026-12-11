"""API-Keys (api.md): MODERATOR/ADMIN erzeugen und widerrufen eigene Keys auf der Kontoseite;
nur ADMIN setzt auto_approve (eigene Keys und in der Nutzerverwaltung)."""

from flask import jsonify
from sqlalchemy import select

from ..auth import admin_required, current_user, moderator_required
from ..errors import ApiError
from ..extensions import db
from ..models import ApiKey, User
from ..models.base import utcnow
from ..openapi import doc
from ..schemas import validate
from ..schemas.api_key import ApiKeyInput, AutoApproveInput
from ..schemas.docs import ApiKeyCreated
from ..tokens import hash_token
from ..users import json_body
from . import api
from .serializers import api_key_json

import secrets

KEY_PREFIX = "jt_"


def new_api_key() -> tuple[str, str]:
    key = KEY_PREFIX + secrets.token_urlsafe(32)
    return key, hash_token(key)


def keys_of(user_id: int) -> list[ApiKey]:
    """Aktive Keys zuerst, jeweils neueste zuerst."""
    return db.session.scalars(
        select(ApiKey).where(ApiKey.user_id == user_id).order_by(
            ApiKey.revoked_at.is_not(None), ApiKey.created_at.desc(), ApiKey.id.desc()
        )
    ).all()


def get_key_or_404(key_id: int, owner: User | None = None) -> ApiKey:
    api_key = db.session.get(ApiKey, key_id)
    if api_key is None or (owner is not None and api_key.user_id != owner.id):
        raise ApiError(404, "not_found", "API key not found")
    return api_key


@api.get("/account/api-keys")
@doc("Konto", key=False)
@moderator_required
def list_own_keys():
    return jsonify(items=[api_key_json(k) for k in keys_of(current_user().id)])


@api.post("/account/api-keys")
@doc("Konto", json=ApiKeyInput, resp={201: ApiKeyCreated}, key=False)
@moderator_required
def create_key():
    """Neuer Key; der Klartext steht nur in dieser Antwort, gespeichert wird der Hash."""
    data = validate(ApiKeyInput, json_body())
    key, key_hash = new_api_key()
    api_key = ApiKey(user=current_user(), name=data.name, key_hash=key_hash)
    db.session.add(api_key)
    db.session.commit()
    return jsonify(item=api_key_json(api_key), key=key), 201


@api.delete("/account/api-keys/<int:key_id>")
@doc("Konto", key=False)
@moderator_required
def revoke_key(key_id: int):
    """Widerrufen (revoked_at setzen); der Key bleibt in der Liste sichtbar."""
    api_key = get_key_or_404(key_id, owner=current_user())
    if api_key.revoked_at is None:
        api_key.revoked_at = utcnow()
        db.session.commit()
    return jsonify(item=api_key_json(api_key))


@api.get("/admin/users/<int:user_id>/api-keys")
@doc("Administration", key=False)
@admin_required
def list_user_keys(user_id: int):
    if db.session.get(User, user_id) is None:
        raise ApiError(404, "not_found", "User not found")
    return jsonify(items=[api_key_json(k) for k in keys_of(user_id)])


@api.patch("/admin/api-keys/<int:key_id>")
@doc("Administration", json=AutoApproveInput, key=False)
@admin_required
def set_auto_approve(key_id: int):
    """auto_approve eines beliebigen Keys setzen (auch eigener Keys von der Kontoseite)."""
    data = validate(AutoApproveInput, json_body())
    api_key = get_key_or_404(key_id)
    api_key.auto_approve = data.auto_approve
    db.session.commit()
    return jsonify(item=api_key_json(api_key))
