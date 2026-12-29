"""Kategorie eines Videos aus dem Titel (importer.md, Einordnung eines Videos)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .titles import JUGGER_TAG, VERSUS

_ANALYSIS = re.compile(r"analyse\b", re.IGNORECASE)          # auch „Analyse in English“
_TUTORIAL = re.compile(r"tutorial\b", re.IGNORECASE)
_SPARBUILDING = re.compile(r"pompfenbau", re.IGNORECASE)
_HIGHLIGHTS = re.compile(r"\bhighlights?\b", re.IGNORECASE)
# Match-Kandidat: „gegen“ (auch ohne Leerzeichen, damit Tippfehler auffallen) oder „vs“
# und dazu „|“, „[Jugger]“ oder „ - “
_MATCH_SEPARATOR = re.compile(rf"gegen|\b{VERSUS}\b")
_MATCH_MARKER = re.compile(rf"\||{JUGGER_TAG}| - ")

# Wort im Titel → weapon_type (sparbuilding)
WEAPONS = {
    "longsword": r"langpompfen?|langschwert(?:er)?",
    "qtip": r"q-?tips?",
    "chain": r"ketten?",
    "shield": r"schild(?:e|er)?",
    "staff": r"stab|stäbe",
    "qwik": r"qwiks?|kurzpompfen?|kurzschwert(?:er)?",
}
_WEAPONS = {weapon: re.compile(rf"\b(?:{words})\b", re.IGNORECASE) for weapon, words in WEAPONS.items()}


@dataclass(frozen=True)
class Category:
    category: str                    # Wert von VideoCategoriesEnum
    weapon_type: str | None = None   # nur bei sparbuilding


def weapon_type(title: str) -> str | None:
    """Genau eine Waffe im Titel → deren Wert, sonst None (keine oder mehrere)."""
    found = [weapon for weapon, pattern in _WEAPONS.items() if pattern.search(title)]
    return found[0] if len(found) == 1 else None


def is_match_candidate(title: str) -> bool:
    return bool(_MATCH_SEPARATOR.search(title) and _MATCH_MARKER.search(title))


def categorize(title: str) -> Category:
    """Erste passende Regel gilt: Analyse, Tutorial, Highlights, Match-Kandidat, sonst other."""
    text = title.strip()
    if _ANALYSIS.match(text):
        return Category("analysis")
    if _TUTORIAL.match(text):
        if _SPARBUILDING.search(text):
            weapon = weapon_type(text)
            return Category("sparbuilding", weapon) if weapon else Category("other")
        return Category("training")
    if _HIGHLIGHTS.search(text):
        return Category("highlights")
    if is_match_candidate(text):
        return Category("match")
    return Category("other")
