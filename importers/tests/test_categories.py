import pytest

from importers.categories import Category, categorize, is_match_candidate, weapon_type
from importers.titles import TournamentReference, tournament_reference

from .test_titles import example_rows


@pytest.mark.parametrize("row", example_rows("titles_matches.tsv"), ids=lambda row: row[0])
def test_example_matches_are_match_candidates(row):
    assert categorize(row[0]) == Category("match")


@pytest.mark.parametrize("row", example_rows("titles_other.tsv"), ids=lambda row: row[0])
def test_example_non_matches(row):
    title, category, weapon, tournament = row
    assert categorize(title) == Category(category, weapon or None)
    if category in ("other", "highlights"):
        name, _, year = tournament.partition("|")
        expected = TournamentReference(name, int(year) if year else None) if name else None
        assert tournament_reference(title, highlights=category == "highlights") == expected


@pytest.mark.parametrize("title, expected", [
    ("Analyse: A gegen B Cup 2025 [Jugger]", Category("analysis")),
    ("analyse in English: A vs B [Jugger]", Category("analysis")),
    ("Tutorial Pompfenbau | Kette", Category("sparbuilding", "chain")),
    ("Tutorial Pompfenbau Langpompfe und Schild", Category("other")),  # mehrere Waffen
    ("Tutorial Pompfenbau", Category("other")),                       # keine Waffe
    ("Tutorial Laufwege", Category("training")),
    ("Highlight des Tages", Category("highlights")),
    ("A gegen B Highlights | Cup 2025 [Jugger]", Category("highlights")),  # vor der Match-Prüfung
    ("Partyhände gegenLikedeeler | Cup 2026 [Jugger]", Category("match")),  # Tippfehler bleibt Match
    ("manu vs luca", Category("other")),
    ("Mael gegen Alle", Category("other")),
    ("Trailer 2026 (Jugger Media Collective)", Category("other")),
])
def test_categorize(title, expected):
    assert categorize(title) == expected


@pytest.mark.parametrize("title, expected", [
    ("Langpompfen bauen", "longsword"), ("Langschwert", "longsword"), ("Q-Tip", "qtip"), ("QTip", "qtip"),
    ("Ketten", "chain"), ("Schild", "shield"), ("Stab", "staff"), ("Stäbe", "staff"),
    ("Qwik", "qwik"), ("Kurzpompfe", "qwik"), ("Kurzschwert", "qwik"),
    ("Stabilität", None), ("Pompfe", None),
])
def test_weapon_type(title, expected):
    assert weapon_type(title) == expected


@pytest.mark.parametrize("title, expected", [
    ("A gegen B | Cup", True), ("A vs B - Cup", True), ("A vs. B [Jugger]", True),
    ("A vs. B [JUGGER]", True),
    ("A Vs B | Cup", True), ("A Vs. B | Cup", True), ("A VS B | Cup", True), ("A VS. B | Cup", True),
    ("A VS B", False), ("MAVS | Cup", False),
    ("A gegen B", False), ("Canvas | Bild", False), ("Mavs | Cup", False),
])
def test_is_match_candidate(title, expected):
    assert is_match_candidate(title) == expected
