"""Paginierung: 20 Einträge pro Seite (seiten.md), Seite per ?page=N."""

from flask import request
from sqlalchemy import func, select

from ..extensions import db

PER_PAGE = 20


def current_page() -> int:
    try:
        return max(1, int(request.args.get("page", 1)))
    except ValueError:
        return 1


def paginate(query, serialize) -> dict:
    page = current_page()
    total = db.session.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    items = db.session.scalars(query.limit(PER_PAGE).offset((page - 1) * PER_PAGE)).all()
    return {
        "items": [serialize(item) for item in items],
        "page": page,
        "per_page": PER_PAGE,
        "total": total,
        "pages": max(1, -(-total // PER_PAGE)),
    }
