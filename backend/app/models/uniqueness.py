"""Eindeutigkeitsprüfung auf Anwendungsebene (siehe datenmodell.md, Eindeutigkeit).

Die Datenbank erzwingt dieselben Regeln über Unique-Indizes. Diese Funktion liefert
vorab die betroffenen Felder, z. B. für HTTP 409 beim Anlegen oder Wiederherstellen.
"""

from sqlalchemy import func, select

from ..extensions import db

# Entität -> Gruppen von Feldern, die gemeinsam eindeutig sind
UNIQUE_FIELDS: dict[str, list[tuple[str, ...]]] = {
    "Tournament": [("name", "start_date")],
    "Team": [("name",)],
    "Channel": [("channel_link",)],
    "Video": [("video_link",)],
    "User": [("username",), ("email",)],
}

# Bei diesen Entitäten zählen gelöschte Einträge mit
INCLUDE_DELETED = {"User"}


def uniqueness_conflicts(obj) -> list[str]:
    """Felder von obj, deren Werte bereits von einem anderen Eintrag belegt sind."""
    model = type(obj)
    conflicts: list[str] = []
    for fields in UNIQUE_FIELDS[model.__name__]:
        query = select(func.count()).select_from(model)
        for field in fields:
            query = query.where(getattr(model, field) == getattr(obj, field))
        if obj.id is not None:
            query = query.where(model.id != obj.id)
        if model.__name__ not in INCLUDE_DELETED:
            query = query.where(model.is_deleted.is_(False))
        with db.session.no_autoflush:
            if db.session.scalar(query):
                conflicts.extend(fields)
    return conflicts
