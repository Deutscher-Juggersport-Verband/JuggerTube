from datetime import date

import pytest

from importers.matching import Matcher, MatchError
from importers.titles import TournamentReference

from .conftest import TEAMS, TOURNAMENTS


@pytest.fixture
def matcher():
    return Matcher(TEAMS, TOURNAMENTS)


def test_match_uses_names_from_juggertube(matcher):
    match = matcher.match("HALBFINALE eclipse gegen RIGOR | 27. Deutsche Meisterschaft 2026 [Jugger]")
    assert match.team_one == "Eclipse"
    assert match.team_two == "Rigor Mortis"  # Name, nicht der Alias aus dem Titel
    assert match.tournament == {"name": "Deutsche Meisterschaft", "start_date": "2026-06-19"}


def test_tournament_alias_and_year(matcher):
    assert matcher.tournament("DM", 2025)["start_date"] == "2025-06-14"
    assert matcher.tournament("Deutsche-Meisterschaft", 2026)["start_date"] == "2026-06-19"


def test_normalized_names_match(matcher):
    assert matcher.team("schergen VON monasteria")["id"] == 5
    assert matcher.tournament("Gussis-Rauferei", 2026)["id"] == 1


@pytest.mark.parametrize("title, code", [
    ("Trainingsvideo", "title_format"),
    ("Nexus gegen Unbekannt | Gussis Rauferei 2026 [Jugger]", "team_not_found"),
    ("Unbekannt gegen Nexus | Gussis Rauferei 2026 [Jugger]", "team_not_found"),
    ("Nexus gegen Eclipse | Gussis Rauferei 2025 [Jugger]", "tournament_not_found"),  # falsches Jahr
    ("Nexus gegen Eclipse | Unbekannter Cup 2026 [Jugger]", "tournament_not_found"),
])
def test_match_errors(matcher, title, code):
    with pytest.raises(MatchError) as exc:
        matcher.match(title)
    assert exc.value.code == code


def test_error_details_name_title_parts(matcher):
    with pytest.raises(MatchError) as exc:
        matcher.match("Nexus gegen Unbekannt | Gussis Rauferei 2026 [Jugger]")
    assert str(exc.value) == "team_not_found (Unbekannt)"
    with pytest.raises(MatchError) as exc:
        matcher.match("Nexus gegen Eclipse | Gussis Rauferei 2025 [Jugger]")
    assert str(exc.value) == "tournament_not_found (Gussis Rauferei 2025)"


def test_ambiguous_team_and_tournament():
    teams = TEAMS + [{"id": 9, "name": "Rigor", "aliases": []}]  # Name = Alias eines anderen Teams
    tournaments = TOURNAMENTS + [{"id": 9, "name": "DM Nord", "start_date": "2026-03-01",
                                  "aliases": ["DM"]}]
    matcher = Matcher(teams, tournaments)
    with pytest.raises(MatchError) as exc:
        matcher.team("Rigor")
    assert exc.value.code == "team_ambiguous"
    assert "Rigor Mortis" in str(exc.value)
    with pytest.raises(MatchError) as exc:
        matcher.tournament("DM", 2026)
    assert exc.value.code == "tournament_ambiguous"
    # anderes Jahr: eindeutig
    assert matcher.tournament("DM", 2025)["id"] == 3


def test_same_entry_matching_twice_is_not_ambiguous():
    matcher = Matcher([{"id": 1, "name": "Pink Pain", "aliases": ["Pink-Pain", "pink pain"]}], [])
    assert matcher.team("PINK PAIN")["id"] == 1


def test_tournament_without_year_uses_latest_before_upload(matcher):
    # DM 2025-06-14 und 2026-06-19
    assert matcher.tournament("DM", None, date(2026, 1, 10))["start_date"] == "2025-06-14"
    assert matcher.tournament("DM", None, date(2026, 6, 19))["start_date"] == "2026-06-19"
    assert matcher.tournament("DM", None)["start_date"] == "2026-06-19"  # ohne Upload-Datum: spätestes


def test_tournament_without_year_errors(matcher):
    with pytest.raises(MatchError) as exc:
        matcher.tournament("DM", None, date(2025, 1, 1))  # beide erst nach dem Upload
    assert str(exc.value) == "tournament_not_found (DM ohne Jahr)"
    tournaments = TOURNAMENTS + [{"id": 9, "name": "DM Nord", "start_date": "2026-06-19", "aliases": ["DM"]}]
    with pytest.raises(MatchError) as exc:
        Matcher(TEAMS, tournaments).tournament("DM", None, date(2026, 7, 1))
    assert exc.value.code == "tournament_ambiguous"


def test_match_without_year_uses_upload_date(matcher):
    match = matcher.match("Nexus gegen Eclipse | Deutsche Meisterschaft", date(2025, 8, 1))
    assert match.tournament == {"name": "Deutsche Meisterschaft", "start_date": "2025-06-14"}


def test_optional_tournament(matcher):
    assert matcher.optional_tournament(TournamentReference("Gussis Rauferei", 2026), date(2026, 6, 1)) == \
        {"name": "Gussis Rauferei", "start_date": "2026-05-30"}
    assert matcher.optional_tournament(TournamentReference("DM", None), date(2026, 7, 1)) == \
        {"name": "Deutsche Meisterschaft", "start_date": "2026-06-19"}
    assert matcher.optional_tournament(TournamentReference("Unbekannt", 2026), date(2026, 6, 1)) is None
    assert matcher.optional_tournament(None, date(2026, 6, 1)) is None
