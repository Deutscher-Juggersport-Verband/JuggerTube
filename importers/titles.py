"""Titel auswerten und Normalisierung (importer.md, Titel auswerten / Normalisierung)."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

# Feste Liste; längere zuerst, damit z. B. HALBFINALE nicht als FINALE erkannt wird
PREFIXES = sorted(
    ["FINALE", "HALBFINALE", "VIERTELFINALE", "SEMIFINAL", "DUAL CAM", "SPIEL UM PLATZ 3"],
    key=len,
    reverse=True,
)

_TITLE = re.compile(r"^(?P<teams>.+?) \| (?P<tournament>.+) (?P<year>\d{4}) \[Jugger\]$")
_TEAM_SEPARATOR = re.compile(r" (?:gegen|vs\.?) ")
_PUNCTUATION = re.compile(r"[-.!'\",:]")
_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})


class TitleFormatError(ValueError):
    pass


@dataclass(frozen=True)
class ParsedTitle:
    team_a: str
    team_b: str
    tournament: str
    year: int


def collapse_spaces(text: str) -> str:
    return " ".join(text.split())


def strip_prefixes(text: str) -> str:
    """Präfixe (auch kombiniert, z. B. „DUAL CAM FINALE“) am Anfang entfernen."""
    changed = True
    while changed:
        changed = False
        for prefix in PREFIXES:
            if text.startswith(prefix + " "):
                text = text[len(prefix) + 1:]
                changed = True
                break
    return text


def parse_title(title: str) -> ParsedTitle:
    """[<Präfix> ]<Team A> gegen <Team B> | <Turnier> <Jahr> [Jugger]"""
    match = _TITLE.match(collapse_spaces(title))
    if not match:
        raise TitleFormatError(title)
    teams = _TEAM_SEPARATOR.split(strip_prefixes(match["teams"]))
    if len(teams) != 2 or not all(t.strip() for t in teams):
        raise TitleFormatError(title)
    return ParsedTitle(
        team_a=teams[0].strip(),
        team_b=teams[1].strip(),
        tournament=match["tournament"].strip(),
        year=int(match["year"]),
    )


def normalize(text: str) -> str:
    """Beide Seiten eines Vergleichs werden gleich normalisiert."""
    text = unicodedata.normalize("NFKC", text).casefold()
    text = text.translate(_UMLAUTS)
    text = _PUNCTUATION.sub(" ", text)
    return collapse_spaces(text)
