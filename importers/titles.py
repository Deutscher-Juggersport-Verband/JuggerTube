"""Titel auswerten und Normalisierung (importer.md, Titel auswerten / Normalisierung)."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

# Präfixe als Muster statt fester Schreibweisen: Groß-/Kleinschreibung egal,
# Nummern und Platzbereiche beliebig (z. B. „QF 9-16“, „Platz 11-12“).
PREFIXES = [
    r"(?:DUAL|MAIN|SIDE)[ -]?CAM",                                # Kameras
    r"(?:WCC )?GRAND FINALS?",
    r"(?:KLEINES |HALB|VIERTEL|ACHTEL)?FINALE?(?: \d+-\d+)?",   # Finale, Halbfinale 9-16 …
    r"(?:SEMI|QUARTER)[ -]?FINALS?",
    r"(?:F|HF|QF|PL|PLATZ|RANK|RNK) \d+(?:-\d+)?",              # F 3-4, HF 9, Platz 5-6 …
    r"SPIEL UM (?:DEN )?(?:PLATZ )?\d+\.?(?: PLATZ)?",          # Spiel um Platz 3 / um den 5 Platz
    r"ROUND ROBIN(?: RUNDE)?",
    r"GRUPPEN(?:PHASE|SPIEL)",
    r"(?:KO|VOR|POWER)[ -]?GRUPPE",
    r"GRUPPE (?:SAMSTAG|SONNTAG|[A-Z]|\d+)",
    r"RELEGATION(?: \d+-\d+| SAMSTAG| SONNTAG)?",
    r"KO[ -]?(?:MATCH|SPIEL|RUNDE)",
    r"REPECHAGE",
    r"SEEDING",
]

# Nur in Klammern, weil sie ohne Klammern zu leicht zu einem Namen gehören
PAREN_ONLY_PREFIXES = [
    r"\d+-\d+",                     # (5-6)
    r"FREITAG|SAMSTAG|SONNTAG",
    r"UNV(?:OLLSTÄNDIG)?\.?",        # (unv), (unvollständig)
]

_WORD = "|".join(PREFIXES)
_TOKEN = rf"(?:{_WORD}|\((?:{_WORD}|{'|'.join(PAREN_ONLY_PREFIXES)})\))"
_SEP = r"(?:\s*[-–:,]\s*|\s+)"
_LEADING_PREFIX = re.compile(rf"^{_TOKEN}{_SEP}", re.IGNORECASE)
_TRAILING_PREFIX = re.compile(rf"{_SEP}{_TOKEN}$", re.IGNORECASE)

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
    while (match := _LEADING_PREFIX.match(text)):
        text = text[match.end():]
    return text


def strip_suffixes(text: str) -> str:
    """Präfixe am Ende entfernen, z. B. „… gegen B (Samstag)“ oder „… gegen B - FINALE“."""
    while (match := _TRAILING_PREFIX.search(text)):
        text = text[:match.start()]
    return text


def parse_title(title: str) -> ParsedTitle:
    """[<Präfix> ]<Team A> gegen <Team B>[ <Präfix>] | [<Präfix> ]<Turnier> <Jahr> [Jugger]"""
    match = _TITLE.match(collapse_spaces(title))
    if not match:
        raise TitleFormatError(title)
    teams = _TEAM_SEPARATOR.split(strip_suffixes(strip_prefixes(match["teams"])))
    if len(teams) != 2 or not all(t.strip() for t in teams):
        raise TitleFormatError(title)
    return ParsedTitle(
        team_a=teams[0].strip(),
        team_b=teams[1].strip(),
        tournament=strip_prefixes(match["tournament"]).strip(),
        year=int(match["year"]),
    )


def normalize(text: str) -> str:
    """Beide Seiten eines Vergleichs werden gleich normalisiert."""
    text = unicodedata.normalize("NFKC", text).casefold()
    text = text.translate(_UMLAUTS)
    text = _PUNCTUATION.sub(" ", text)
    return collapse_spaces(text)
