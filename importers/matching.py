"""Zuordnung von Teams und Turnier über Name/Aliase und Jahr bzw. Upload-Datum (importer.md, Zuordnung)."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date

from .titles import ParsedTitle, TitleFormatError, TournamentReference, normalize, parse_title


class MatchError(Exception):
    """code: title_format, team_not_found, team_ambiguous, tournament_not_found, tournament_ambiguous"""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(code)
        self.code = code
        self.detail = detail

    def __str__(self) -> str:
        return f"{self.code} ({self.detail})" if self.detail else self.code


@dataclass(frozen=True)
class Match:
    team_one: str
    team_two: str
    tournament: dict  # {"name", "start_date"}


def tournament_ref(tournament: dict) -> dict:
    """Turnier im Import: Name + Startdatum."""
    return {"name": tournament["name"], "start_date": tournament["start_date"]}


def _keys(entry: dict) -> set[str]:
    return {normalize(text) for text in [entry["name"], *(entry.get("aliases") or [])] if normalize(text)}


class Matcher:
    def __init__(self, teams: list[dict], tournaments: list[dict]):
        self._teams: dict[str, dict[int, dict]] = defaultdict(dict)
        for team in teams:
            for key in _keys(team):
                self._teams[key][team["id"]] = team
        self._tournaments: dict[str, dict[int, dict]] = defaultdict(dict)
        for tournament in tournaments:
            for key in _keys(tournament):
                self._tournaments[key][tournament["id"]] = tournament

    def team(self, name: str) -> dict:
        found = list(self._teams.get(normalize(name), {}).values())
        if not found:
            raise MatchError("team_not_found", name)
        if len(found) > 1:
            raise MatchError("team_ambiguous", f"{name}: " + ", ".join(sorted(t["name"] for t in found)))
        return found[0]

    def tournament(self, name: str, year: int | None, uploaded: date | None = None) -> dict:
        """Mit Jahr: Jahr von start_date. Ohne Jahr: spätestes Turnier, das nicht nach dem Upload begann."""
        candidates = list(self._tournaments.get(normalize(name), {}).values())
        if year is not None:
            found = [t for t in candidates if int(t["start_date"][:4]) == year]
            label = f"{name} {year}"
        else:
            if uploaded is not None:
                candidates = [t for t in candidates if t["start_date"] <= uploaded.isoformat()]
            latest = max((t["start_date"] for t in candidates), default=None)
            found = [t for t in candidates if t["start_date"] == latest]
            label = f"{name} ohne Jahr"
        if not found:
            raise MatchError("tournament_not_found", label)
        if len(found) > 1:
            names = ", ".join(sorted(f"{t['name']} ({t['start_date']})" for t in found))
            raise MatchError("tournament_ambiguous", f"{label}: {names}")
        return found[0]

    def optional_tournament(self, reference: TournamentReference | None, uploaded: date) -> dict | None:
        """Turnier für Gesamtvideos und Highlights: nur bei eindeutigem Treffer, sonst None."""
        if reference is None:
            return None
        try:
            return tournament_ref(self.tournament(reference.name, reference.year, uploaded))
        except MatchError:
            return None

    def match(self, title: str, uploaded: date | None = None) -> Match:
        try:
            parsed: ParsedTitle = parse_title(title)
        except TitleFormatError:
            raise MatchError("title_format") from None
        team_one = self.team(parsed.team_a)
        team_two = self.team(parsed.team_b)
        tournament = self.tournament(parsed.tournament, parsed.year, uploaded)
        return Match(team_one=team_one["name"], team_two=team_two["name"], tournament=tournament_ref(tournament))
