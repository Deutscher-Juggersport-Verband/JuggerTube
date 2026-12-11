"""Zuordnung von Teams und Turnier über Name/Aliase und Jahr (importer.md, Zuordnung)."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from .titles import ParsedTitle, TitleFormatError, normalize, parse_title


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


def _keys(entry: dict) -> set[str]:
    return {normalize(text) for text in [entry["name"], *(entry.get("aliases") or [])] if normalize(text)}


class Matcher:
    def __init__(self, teams: list[dict], tournaments: list[dict]):
        self._teams: dict[str, dict[int, dict]] = defaultdict(dict)
        for team in teams:
            for key in _keys(team):
                self._teams[key][team["id"]] = team
        self._tournaments: dict[tuple[str, int], dict[int, dict]] = defaultdict(dict)
        for tournament in tournaments:
            year = int(tournament["start_date"][:4])
            for key in _keys(tournament):
                self._tournaments[(key, year)][tournament["id"]] = tournament

    def team(self, name: str) -> dict:
        found = list(self._teams.get(normalize(name), {}).values())
        if not found:
            raise MatchError("team_not_found", name)
        if len(found) > 1:
            raise MatchError("team_ambiguous", f"{name}: " + ", ".join(sorted(t["name"] for t in found)))
        return found[0]

    def tournament(self, name: str, year: int) -> dict:
        found = list(self._tournaments.get((normalize(name), year), {}).values())
        if not found:
            raise MatchError("tournament_not_found", f"{name} {year}")
        if len(found) > 1:
            names = ", ".join(sorted(f"{t['name']} ({t['start_date']})" for t in found))
            raise MatchError("tournament_ambiguous", f"{name} {year}: {names}")
        return found[0]

    def match(self, title: str) -> Match:
        try:
            parsed: ParsedTitle = parse_title(title)
        except TitleFormatError:
            raise MatchError("title_format") from None
        team_one = self.team(parsed.team_a)
        team_two = self.team(parsed.team_b)
        tournament = self.tournament(parsed.tournament, parsed.year)
        return Match(
            team_one=team_one["name"],
            team_two=team_two["name"],
            tournament={"name": tournament["name"], "start_date": tournament["start_date"]},
        )
