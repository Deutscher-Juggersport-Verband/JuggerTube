"""Turniere, Teams, Kanäle: Listen (Verwaltung), Auswahl, Anlegen, Bearbeiten, Soft Delete."""

from functools import partial
from dataclasses import dataclass
from typing import Callable

from flask import jsonify
from sqlalchemy import select

from ..auth import moderator_required
from ..errors import ApiError
from ..extensions import db
from ..models import Channel, Team, Tournament, uniqueness_conflicts
from ..schemas import ChannelInput, TeamInput, TournamentInput, validate
from ..users import json_body
from ..openapi import doc
from ..schemas.docs import PageQuery
from . import api
from .pagination import paginate
from .serializers import channel_json, team_json, tournament_json


@dataclass
class EntityConfig:
    path: str
    model: type
    schema: type
    serialize: Callable
    order_by: Callable  # -> Liste von Sortierausdrücken (seiten.md, Listenseiten)


ENTITIES = [
    EntityConfig("tournaments", Tournament, TournamentInput, partial(tournament_json, aliases=True),
                 lambda: [Tournament.start_date.desc(), Tournament.name]),
    EntityConfig("teams", Team, TeamInput, partial(team_json, aliases=True), lambda: [Team.name]),
    EntityConfig("channels", Channel, ChannelInput, channel_json, lambda: [Channel.name]),
]


def get_active_or_404(model, entity_id: int):
    obj = db.session.get(model, entity_id)
    if obj is None or obj.is_deleted:
        raise ApiError(404, "not_found", "Entry not found")
    return obj


def raise_on_conflicts(obj) -> None:
    conflicts = uniqueness_conflicts(obj)
    if conflicts:
        db.session.rollback()
        raise ApiError.many(409, [
            {"code": "taken", "field": field, "message": f"{field} is already taken"}
            for field in conflicts
        ])


def register_entity_routes(config: EntityConfig) -> None:
    model, name = config.model, config.path

    def active():
        return select(model).where(model.is_deleted.is_(False))

    @moderator_required
    def list_entries():
        return jsonify(paginate(active().order_by(*config.order_by()), config.serialize))

    def options():
        """Alle nicht gelöschten Einträge für Auswahllisten (öffentlich, z. B. Video einreichen)."""
        items = db.session.scalars(active().order_by(model.name)).all()
        return jsonify(items=[config.serialize(item) for item in items])

    @moderator_required
    def get_entry(entity_id: int):
        return jsonify(item=config.serialize(get_active_or_404(model, entity_id)))

    @moderator_required
    def create_entry():
        data = validate(config.schema, json_body())
        obj = model(**data.model_dump())
        raise_on_conflicts(obj)
        db.session.add(obj)
        db.session.commit()
        return jsonify(item=config.serialize(obj)), 201

    @moderator_required
    def update_entry(entity_id: int):
        obj = get_active_or_404(model, entity_id)
        data = validate(config.schema, json_body())
        for field, value in data.model_dump().items():
            setattr(obj, field, value)
        raise_on_conflicts(obj)
        db.session.commit()
        return jsonify(item=config.serialize(obj))

    @moderator_required
    def delete_entry(entity_id: int):
        obj = get_active_or_404(model, entity_id)
        obj.is_deleted = True  # verknüpfte Videos bleiben unverändert (datenmodell.md)
        db.session.commit()
        return "", 204

    def documented(view, op: str, **kw):
        return doc("Entitäten", operation_id=f"{name}_{op}", **kw)(view)

    list_entries = documented(list_entries, "list", query=PageQuery)
    options = documented(options, "options")
    get_entry = documented(get_entry, "get")
    create_entry = documented(create_entry, "create", json=config.schema)
    update_entry = documented(update_entry, "update", json=config.schema)
    delete_entry = documented(delete_entry, "delete")

    api.add_url_rule(f"/{name}", f"{name}_list", list_entries, methods=["GET"])
    api.add_url_rule(f"/{name}/options", f"{name}_options", options, methods=["GET"])
    api.add_url_rule(f"/{name}/<int:entity_id>", f"{name}_get", get_entry, methods=["GET"])
    api.add_url_rule(f"/{name}", f"{name}_create", create_entry, methods=["POST"])
    api.add_url_rule(f"/{name}/<int:entity_id>", f"{name}_update", update_entry, methods=["PUT"])
    api.add_url_rule(f"/{name}/<int:entity_id>", f"{name}_delete", delete_entry, methods=["DELETE"])


for entity in ENTITIES:
    register_entity_routes(entity)
