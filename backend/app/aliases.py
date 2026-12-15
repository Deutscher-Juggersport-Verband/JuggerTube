"""Aliase von Turnieren und Teams: Suche in Listen und Doppelungsprüfung (datenmodell.md, Aliase)."""

import re
import unicodedata

from sqlalchemy import String, cast, extract, func, or_, select

from .extensions import db
from .models import Tournament

_PUNCTUATION = re.compile(r"[-.!'\",:]")
_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})


def normalize(text: str) -> str:
    """Wie die Normalisierung der Importer (importer.md), damit gleiche Treffer gleich bewertet werden."""
    text = unicodedata.normalize("NFKC", text).casefold().translate(_UMLAUTS)
    return " ".join(_PUNCTUATION.sub(" ", text).split())


def search_condition(model, term: str, include_aliases: bool):
    """Teilstring im Namen, optional auch in einem der Aliase (Groß-/Kleinschreibung egal)."""
    condition = model.name.icontains(term, autoescape=True)
    if include_aliases and hasattr(model, "aliases"):
        # JSON-Liste als Text durchsuchen; LOWER, da JSON-Text binär verglichen wird
        aliases_text = func.lower(cast(model.aliases, String))
        condition = or_(condition, aliases_text.contains(term.lower(), autoescape=True))
    return condition


def tournament_alias_conflicts(obj: Tournament) -> list[dict]:
    """Aliase von obj, die im selben Jahr schon Name oder Alias eines anderen Turniers sind.

    Solche Doppelungen machen die Zuordnung der Importer mehrdeutig (Turnier = Name/Alias + Jahr).
    """
    if not obj.aliases:
        return []
    query = select(Tournament).where(
        Tournament.is_deleted.is_(False),
        extract("year", Tournament.start_date) == obj.start_date.year,
    )
    if obj.id is not None:
        query = query.where(Tournament.id != obj.id)
    with db.session.no_autoflush:
        others = db.session.scalars(query.order_by(Tournament.start_date, Tournament.name)).all()

    taken: dict[str, Tournament] = {}
    for other in others:
        for text in [other.name, *(other.aliases or [])]:
            taken.setdefault(normalize(text), other)

    errors = []
    for index, alias in enumerate(obj.aliases):
        other = taken.get(normalize(alias))
        if other is not None:
            errors.append({
                "code": "alias_taken",
                "field": f"aliases.{index}",
                "message": f"Alias is already used by {other.name} ({other.start_date.isoformat()})",
                "conflict": other.name,
                "conflict_start_date": other.start_date.isoformat(),
            })
    return errors
