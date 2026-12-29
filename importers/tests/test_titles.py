import pytest

from importers.titles import (ParsedTitle, TitleFormatError, TournamentReference, normalize, parse_title,
                              tournament_reference)

from .conftest import FIXTURES


@pytest.mark.parametrize("title, expected", [
    # Beispiele aus importer.md
    ("Nexus gegen Anima Equorum | Gussis Rauferei 2026 [Jugger]",
     ParsedTitle("Nexus", "Anima Equorum", "Gussis Rauferei", 2026)),
    ("HALBFINALE Eclipse gegen Rigor Mortis | 27. Deutsche Meisterschaft 2026 [Jugger]",
     ParsedTitle("Eclipse", "Rigor Mortis", "27. Deutsche Meisterschaft", 2026)),
    ("DUAL CAM Anima Equorum gegen Schergen von Monasteria | 27. Deutsche Meisterschaft 2026 [Jugger]",
     ParsedTitle("Anima Equorum", "Schergen von Monasteria", "27. Deutsche Meisterschaft", 2026)),
    # Präfixe, auch kombiniert
    ("FINALE A gegen B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("VIERTELFINALE A gegen B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("SEMIFINAL A gegen B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("SPIEL UM PLATZ 3 A gegen B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("DUAL CAM FINALE A gegen B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("DUAL CAM SPIEL UM PLATZ 3 A gegen B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    # Trenner vs / vs.
    ("A vs B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("A vs. B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    # mehrfache Leerzeichen
    ("  FINALE   Pink  Pain   gegen  Rigor Mortis  |  Bembel  Cup   2025  [Jugger] ",
     ParsedTitle("Pink Pain", "Rigor Mortis", "Bembel Cup", 2025)),
    # Präfix-Wörter mitten im Namen bleiben erhalten
    ("Team FINALE gegen B | Cup 2025 [Jugger]", ParsedTitle("Team FINALE", "B", "Cup", 2025)),
    # Groß-/Kleinschreibung und Nummern beliebig
    ("Kleines Finale A gegen B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("QF 9-16 A gegen B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("Platz 11-12 A gegen B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("Spiel um den 5 Platz A gegen B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("MainCam Semi Final A gegen B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("(KO-Match) A gegen B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("FINALE - A gegen B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    # Präfixe am Ende der Teams
    ("A gegen B (Samstag) | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("A gegen B - (Gruppe Samstag) | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("A gegen B (QF 1-8) (unvollständig) | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("A gegen B Halbfinale | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("DUAL CAM A gegen B (5-6) | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    # Präfixe nach dem |
    ("A gegen B | FINALE Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("A gegen B | (Relegation 1-16) Bembel Cup 2025 [Jugger]", ParsedTitle("A", "B", "Bembel Cup", 2025)),
    # Klammer-Präfixe ohne Klammern und Namensteile bleiben erhalten
    ("A gegen Team 5-6 | Cup 2025 [Jugger]", ParsedTitle("A", "Team 5-6", "Cup", 2025)),
    ("A gegen B Samstag | Cup 2025 [Jugger]", ParsedTitle("A", "B Samstag", "Cup", 2025)),
    ("A gegen B | Finale 2025 [Jugger]", ParsedTitle("A", "B", "Finale", 2025)),
    # Endung optional, Text nach [Jugger] wird ignoriert
    ("A gegen B | Cup 2025", ParsedTitle("A", "B", "Cup", 2025)),
    ("A gegen B | Cup 2025 | [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("A gegen B | Cup | Jugger", ParsedTitle("A", "B", "Cup", None)),
    ("A gegen B | Cup 2024 [Jugger] +Live-Kommentar", ParsedTitle("A", "B", "Cup", 2024)),
    # | ohne Leerzeichen; ohne | trennt das erste „ - “ nach den Teams
    ("A gegen B| Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("A gegen B (KO-Match)| Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("A vs. B - 10. Kieler Nordderby", ParsedTitle("A", "B", "10. Kieler Nordderby", None)),
    ("A vs. B - Kieler Nordderby 2026 +verlorener Zug", ParsedTitle("A", "B", "Kieler Nordderby", 2026)),
    # Jahr optional und nur als eigenständige Zahl; Zusätze danach entfallen
    ("A gegen B | Cup [Jugger]", ParsedTitle("A", "B", "Cup", None)),
    ("A gegen B | Cup 25 [Jugger]", ParsedTitle("A", "B", "Cup 25", None)),
    ("A vs B | WCC2020+ [Jugger]", ParsedTitle("A", "B", "WCC2020+", None)),
    ("A gegen B | 2. Nürnberg Open - RitterSport2024 [Jugger]",
     ParsedTitle("A", "B", "2. Nürnberg Open - RitterSport2024", None)),
    ("A gegen B | 8. Leipziger Juggernächte 2024 Double Match [Jugger]",
     ParsedTitle("A", "B", "8. Leipziger Juggernächte", 2024)),
    ("A vs. B | Hagener Winterliga 2023 1.Spieltag [Jugger]", ParsedTitle("A", "B", "Hagener Winterliga", 2023)),
    ("A vs B | 19 Bayrische Meisterschaft Tag 2", ParsedTitle("A", "B", "19 Bayrische Meisterschaft", None)),
    ("A gegen B | Cup 2025 2025 [Jugger]", ParsedTitle("A", "B", "Cup 2025", 2025)),
    # mehrere Präfixe in Klammern, „und“ zwischen Präfixen, GRAND FINAL mit Kürzel und Jahr
    ("A gegen B (Finale, Maincam) | Cup [Jugger]", ParsedTitle("A", "B", "Cup", None)),
    ("A gegen B | Halbfinale und Gruppenspiel 8. Württemberg Cup 2023 [Jugger]",
     ParsedTitle("A", "B", "8. Württemberg Cup", 2023)),
    ("GRAND FINAL WCC 2023 A vs B | World Club Championship 2023 | [Jugger]",
     ParsedTitle("A", "B", "World Club Championship", 2023)),
    # Kennzeichnung in Großbuchstaben
    ("A gegen B | Cup 2025 [JUGGER]", ParsedTitle("A", "B", "Cup", 2025)),
    ("A gegen B | Cup | [JUGGER] +Live-Kommentar", ParsedTitle("A", "B", "Cup", None)),
    # Schreibweisen von „vs“
    ("A Vs B | Cup 2025", ParsedTitle("A", "B", "Cup", 2025)),
    ("A Vs. B | Cup 2025", ParsedTitle("A", "B", "Cup", 2025)),
    ("A VS B | Cup 2025", ParsedTitle("A", "B", "Cup", 2025)),
    ("A VS. B - Cup 2025", ParsedTitle("A", "B", "Cup", 2025)),
    # weitere Präfixe
    ("MULTICAM FINALE A gegen B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("Multi-Cam A gegen B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("VF 9-16 A gegen B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("Re-Relegation A gegen B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("A gegen B | Re-Relegation 1-8 Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("A gegen B (Q8) | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("(Platzierung) A gegen B | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    ("A gegen B (Platzierung, Q8) | Cup 2025 [Jugger]", ParsedTitle("A", "B", "Cup", 2025)),
    # nur in Klammern: ohne Klammern Teil des Namens
    ("A gegen B Q8 | Cup 2025 [Jugger]", ParsedTitle("A", "B Q8", "Cup", 2025)),
    ("A gegen B Platzierung | Cup 2025 [Jugger]", ParsedTitle("A", "B Platzierung", "Cup", 2025)),
])
def test_parse_title(title, expected):
    assert parse_title(title) == expected


@pytest.mark.parametrize("title", [
    "Trainingsvideo aus Basel",
    "A gegen B Cup 2025 [Jugger]",               # weder | noch „ - “
    "A und B | Cup 2025 [Jugger]",               # ohne Trenner
    "A gegen B gegen C | Cup 2025 [Jugger]",     # drei Teams
    "Agegen B | Cup 2025 [Jugger]",              # Trenner ohne Leerzeichen
    "FINALE gegen B | Cup 2025 [Jugger]",        # Team A fehlt nach dem Präfix
    "A gegen B | 2025 [Jugger]",                 # Turniername fehlt
    "A gegen B | Finale - 2025 [Jugger]",        # nach dem Präfix bleibt kein Turniername
    "A gegenB | Cup 2025 [Jugger]",              # gegen ohne Leerzeichen danach
])
def test_title_format_errors(title):
    with pytest.raises(TitleFormatError):
        parse_title(title)


@pytest.mark.parametrize("text, expected", [
    ("Gussis Rauferei", "gussis rauferei"),
    ("Schergen von Mönchengladbach", "schergen von moenchengladbach"),
    ("Grüne Füße", "gruene fuesse"),
    ("Straße", "strasse"),
    ("27. Deutsche-Meisterschaft!", "27 deutsche meisterschaft"),
    ("Rock'n'Roll, \"Jugger\": Cup", "rock n roll jugger cup"),
    ("  viele    Leerzeichen ", "viele leerzeichen"),
    ("ＦＵＬＬ ｗｉｄｔｈ", "full width"),  # NFKC
])
def test_normalize(text, expected):
    assert normalize(text) == expected


def example_rows(name: str) -> list[list[str]]:
    """Beispieltitel aus den Fehlerlisten (fixtures/*.tsv): Titel, Kategorie, erwartete Werte."""
    return [line.split("\t") for line in (FIXTURES / name).read_text(encoding="utf-8").splitlines()]


@pytest.mark.parametrize("row", example_rows("titles_matches.tsv"), ids=lambda row: row[0])
def test_example_match_titles(row):
    title, _category, *expected = row
    if expected == ["title_format"]:
        with pytest.raises(TitleFormatError):
            parse_title(title)
        return
    team_a, team_b, tournament, year = expected
    assert parse_title(title) == ParsedTitle(team_a, team_b, tournament, int(year) if year else None)


@pytest.mark.parametrize("title, expected", [
    ("Freiburg Derby 2024 [Jugger]", TournamentReference("Freiburg Derby", 2024)),
    ("Freiburg Derby 2024 [JUGGER]", TournamentReference("Freiburg Derby", 2024)),
    ("1. Donauinsel Derby 05-2025 [Jugger]", TournamentReference("1. Donauinsel Derby", 2025)),
    ("Gruppe 3 | 3. Rheinische Meisterschaft 2022 [Jugger]", TournamentReference("3. Rheinische Meisterschaft", 2022)),
    ("FINALE Cup [Jugger]", TournamentReference("Cup", None)),
    ("Trailer 2026 (Jugger Media Collective)", None),  # ohne [Jugger] kein Gesamtvideo
    ("2025 [Jugger]", None),
])
def test_tournament_reference_of_full_videos(title, expected):
    assert tournament_reference(title) == expected


@pytest.mark.parametrize("title, expected", [
    ("JBB Qwik Highlights 2-2023", TournamentReference("JBB Qwik", 2023)),
    ("Highlights | Bembel Cup 2025 [Jugger]", TournamentReference("Bembel Cup", 2025)),
    ("Highlights", None),
])
def test_tournament_reference_of_highlights(title, expected):
    assert tournament_reference(title, highlights=True) == expected
