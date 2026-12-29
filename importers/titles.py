"""Titel auswerten und Normalisierung (importer.md, Titel auswerten / Normalisierung)."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

# Präfixe als Muster statt fester Schreibweisen: Groß-/Kleinschreibung egal,
# Nummern und Platzbereiche beliebig (z. B. „QF 9-16“, „Platz 11-12“).
PREFIXES = [
    r"(?:DUAL|MAIN|SIDE|MULTI)[ -]?CAM",                          # Kameras
    r"(?:WCC )?GRAND FINALS?(?: WCC)?(?: \d{4})?",                # auch „GRAND FINAL WCC 2023“
    r"(?:KLEINES |HALB|VIERTEL|ACHTEL)?FINALE?(?: \d+-\d+)?",   # Finale, Halbfinale 9-16 …
    r"(?:SEMI|QUARTER)[ -]?FINALS?",
    r"(?:F|HF|VF|QF|PL|PLATZ|RANK|RNK) \d+(?:-\d+)?",           # F 3-4, HF 9, VF 9-16, Platz 5-6 …
    r"SPIEL UM (?:DEN )?(?:PLATZ )?\d+\.?(?: PLATZ)?",          # Spiel um Platz 3 / um den 5 Platz
    r"ROUND ROBIN(?: RUNDE)?",
    r"GRUPPEN(?:PHASE|SPIEL)",
    r"(?:KO|VOR|POWER)[ -]?GRUPPE",
    r"GRUPPE (?:SAMSTAG|SONNTAG|[A-Z]|\d+)",
    r"(?:RE[ -]?)?RELEGATION(?: \d+-\d+| SAMSTAG| SONNTAG)?",        # auch Re-Relegation
    r"KO[ -]?(?:MATCH|SPIEL|RUNDE)",
    r"REPECHAGE",
    r"SEEDING",
]

# Nur in Klammern, weil sie ohne Klammern zu leicht zu einem Namen gehören
PAREN_ONLY_PREFIXES = [
    r"\d+-\d+",                     # (5-6)
    r"FREITAG|SAMSTAG|SONNTAG",
    r"UNV(?:OLLSTÄNDIG)?\.?",        # (unv), (unvollständig)
    r"Q\d+",                        # (Q8)
    r"PLATZIERUNG",
]

_WORD = "|".join(PREFIXES)
_IN_PARENS = rf"(?:{_WORD}|{'|'.join(PAREN_ONLY_PREFIXES)})"
# In Klammern auch mehrere, getrennt durch Komma oder Leerzeichen: „(Finale, Maincam)“
_TOKEN = rf"(?:{_WORD}|\({_IN_PARENS}(?:(?:\s*,\s*|\s+){_IN_PARENS})*\))"
_SEP = r"(?:\s*[-–:,]\s*|\s+und\s+|\s+)"
_LEADING_PREFIX = re.compile(rf"^{_TOKEN}{_SEP}", re.IGNORECASE)
_TRAILING_PREFIX = re.compile(rf"{_SEP}{_TOKEN}$", re.IGNORECASE)

# Kennzeichnung im Titel, in beiden Schreibweisen
JUGGER_TAG = r"\[(?:Jugger|JUGGER)\]"
_JUGGER_TAG = re.compile(JUGGER_TAG)
# Endung: „[Jugger]“ (Text danach wird ignoriert), „| [Jugger]“, „| Jugger“ oder keine
_ENDING = re.compile(rf"\s*\|\s*Jugger$|(?:\s*\|)?\s*{JUGGER_TAG}.*$")
_PART_SEPARATOR = re.compile(r"\s*\|\s*")
VERSUS = r"(?:vs|Vs|VS)"
_TEAM_SEPARATOR = re.compile(rf" (?:gegen|{VERSUS}\.?) ")
# Jahr: eigenständige Zahl 1900–2099; an ein Wort angehängt („WCC2020+“) gehört sie zum Namen
_YEAR = re.compile(r"(?:(?<=\s)|^)((?:19|20)\d{2})(?=\s|$)")
_MONTH_YEAR = re.compile(r"(?:(?<=\s)|^)(?:\d{1,2}-)?((?:19|20)\d{2})(?=\s|$)")
# Zusätze am Ende eines Turniernamens ohne Jahr
_TOURNAMENT_SUFFIX = re.compile(
    r"\s+(?:Tag \d+|\d+\.\s*Spieltag|Double Match|Match \d+(?: und \d+)?)$", re.IGNORECASE)
_NAME_EDGES = " -–:,"
_HIGHLIGHT = re.compile(r"\bhighlights?\b", re.IGNORECASE)

_PUNCTUATION = re.compile(r"[-.!'\",:]")
_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})


class TitleFormatError(ValueError):
    pass


@dataclass(frozen=True)
class ParsedTitle:
    team_a: str
    team_b: str
    tournament: str
    year: int | None


@dataclass(frozen=True)
class TournamentReference:
    name: str
    year: int | None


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


def split_year(text: str, *, month_year: bool = False) -> tuple[str, int | None]:
    """Letzte eigenständige Jahreszahl abtrennen; Text danach ist ein Zusatz und entfällt."""
    years = list((_MONTH_YEAR if month_year else _YEAR).finditer(text))
    if not years:
        return text, None
    last = years[-1]
    return text[:last.start()].rstrip(), int(last[1])


def _tournament_name(text: str) -> str:
    return strip_prefixes(text).strip(_NAME_EDGES)


def parse_title(title: str) -> ParsedTitle:
    """[<Präfixe> ]<Team A> gegen <Team B>[ <Präfixe>] | [<Präfixe> ]<Turnier>[ <Jahr>][ <Zusatz>][ [Jugger]]"""
    text = _ENDING.sub("", collapse_spaces(title))
    if "|" in text:
        teams, tournament = _PART_SEPARATOR.split(text, maxsplit=1)
    else:
        # ohne „|“ trennt das erste „ - “ nach dem Team-Trenner
        separator = _TEAM_SEPARATOR.search(text)
        dash = text.find(" - ", separator.end()) if separator else -1
        if dash < 0:
            raise TitleFormatError(title)
        teams, tournament = text[:dash], text[dash + 3:]

    team_names = _TEAM_SEPARATOR.split(strip_suffixes(strip_prefixes(teams)))
    if len(team_names) != 2 or not all(t.strip() for t in team_names):
        raise TitleFormatError(title)

    name, year = split_year(tournament)
    if year is None:
        name = _TOURNAMENT_SUFFIX.sub("", name)
    name = _tournament_name(name)  # Präfixe erst nach dem Jahr entfernen
    if not name:
        raise TitleFormatError(title)
    return ParsedTitle(team_a=team_names[0].strip(), team_b=team_names[1].strip(), tournament=name, year=year)


def tournament_reference(title: str, *, highlights: bool = False) -> TournamentReference | None:
    """Turnier eines Gesamtvideos (Titel mit „[Jugger]“) oder Highlight-Videos, falls erkennbar.

    Text vor „[Jugger]“, bei „|“ nur der Teil danach, Präfixe entfernt; Jahr auch als „05-2025“.
    Highlights: das Wort „Highlight(s)“ entfällt, „[Jugger]“ ist nicht nötig.
    """
    text = collapse_spaces(title)
    if (tag := _JUGGER_TAG.search(text)):
        text = text[:tag.start()]
    elif not highlights:
        return None
    if highlights:
        text = collapse_spaces(_HIGHLIGHT.sub(" ", text))
    if "|" in text:
        text = text.split("|", 1)[1]
    name, year = split_year(text.strip(), month_year=True)
    name = _tournament_name(name)
    return TournamentReference(name, year) if name else None


def normalize(text: str) -> str:
    """Beide Seiten eines Vergleichs werden gleich normalisiert."""
    text = unicodedata.normalize("NFKC", text).casefold()
    text = text.translate(_UMLAUTS)
    text = _PUNCTUATION.sub(" ", text)
    return collapse_spaces(text)
