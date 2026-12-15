import pytest

from importers.titles import ParsedTitle, TitleFormatError, normalize, parse_title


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
])
def test_parse_title(title, expected):
    assert parse_title(title) == expected


@pytest.mark.parametrize("title", [
    "Trainingsvideo aus Basel",
    "A gegen B | Cup 2025",                      # ohne [Jugger]
    "A gegen B | Cup [Jugger]",                  # ohne Jahr
    "A gegen B | Cup 25 [Jugger]",               # Jahr nicht vierstellig
    "A gegen B Cup 2025 [Jugger]",               # ohne |
    "A und B | Cup 2025 [Jugger]",               # ohne Trenner
    "A gegen B gegen C | Cup 2025 [Jugger]",     # drei Teams
    "Agegen B | Cup 2025 [Jugger]",              # Trenner ohne Leerzeichen
    "FINALE gegen B | Cup 2025 [Jugger]",        # Team A fehlt nach dem Präfix
    "A gegen B | 2025 [Jugger]",                 # Turniername fehlt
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
