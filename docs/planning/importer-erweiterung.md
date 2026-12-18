# Importer-Erweiterung: mehr Titelformen und Nicht-Matches

Status: Konzept, alle Punkte bestätigt. Nach der Umsetzung wandern die Inhalte in [importer.md](importer.md) und [datenmodell.md](datenmodell.md); diese Datei entfällt dann.

## Ziel

1. Match-Titel in mehr Schreibweisen erkennen (Beispiele: `Matches.txt`, 95 Titel, bisher alle `title_format`).
2. Videos, die keine Matches sind, nicht mehr als Fehler melden, sondern mit passender Kategorie importieren (Beispiele: `other videos.txt`, 224 Titel).
3. Bisher erkannte Titel werden genau wie bisher ausgewertet.
4. Die Einordnung gilt für alle Kanäle gleich (keine Einstellung pro Kanal).

## Einordnung eines Videos

Jeder Titel wird der Reihe nach geprüft; die erste passende Regel gilt. Groß-/Kleinschreibung ist bei den Schlüsselwörtern egal.

| # | Regel | Kategorie | Beispiel |
|---|---|---|---|
| 1 | Titel beginnt mit `Analyse` (auch `Analyse in English`) | `analysis` | `Analyse: Cranium gegen WTF 9. Kieler Nordderby 2025 [Jugger]` |
| 2 | Titel beginnt mit `Tutorial` und enthält `Pompfenbau` | `sparbuilding` | `Tutorial Pompfenbau \| Langpompfe 2021[Jugger]` |
| 3 | Titel beginnt mit `Tutorial` (sonst) | `training` | – |
| 4 | Titel enthält das Wort `Highlight` oder `Highlights` | `highlights` (Turnier, wenn möglich) | `JBB Qwik Highlights 2-2023` |
| 5 | Match-Kandidat: Titel enthält `gegen` oder `vs` (als Wort) **und** `\|`, `[Jugger]` oder ` - ` | `match` (siehe [Match-Titel](#match-titel)) | `Schatten gegen HaWu GT \| 3. Darmstädter Meisterschaft 2026` |
| 6 | alles andere | `other` (siehe [Sonstiges](#sonstiges-other)); Pompfenbau-Tutorial ohne erkennbare Waffe ebenfalls | `Alex pt 11`, `manu vs luca`, `Freiburg Derby 2024 [Jugger]` |

- Analyse, Tutorial und Highlights stehen vor der Match-Prüfung, weil solche Titel auch `gegen` und `[Jugger]` enthalten können.
- Ein Match-Kandidat, der nicht zu den Match-Regeln passt, bleibt ein Fehler `title_format` in der Fehlerliste und wird nicht als `other` importiert. So fallen Tippfehler auf (z. B. `Leipziger Partyhände gegenLikedeeler | …`).
- Kurze Clips mit `vs`/`gegen` ohne `|`, `[Jugger]` und ` - ` (`manu vs luca`, `Mael gegen Alle`) sind keine Match-Kandidaten und werden `other`.
- Probe mit den Beispieldateien: `other videos.txt` → 31 `analysis`, 1 `sparbuilding`, 5 `highlights`, 187 `other` (davon 6 Turnier-Gesamtvideos), kein Match-Kandidat. `Matches.txt` → alle 95 Match-Kandidaten.

## Match-Titel

### Aufbau

```text
[<Präfixe> ]<Team A> <Trenner> <Team B>[ <Präfixe>] <Teil-Trenner> [<Präfixe> ]<Turnier>[ <Jahr>][ <Zusatz>][<Endung>][ <Rest>]
```

### Regeln (Änderungen gegenüber [importer.md](importer.md))

| # | Regel | Beispiel |
|---|---|---|
| M1 | Endung optional: `[Jugger]`, `\| [Jugger]`, `\| Jugger` oder keine. Text nach `[Jugger]` wird ignoriert. | `… 2026`, `… 2023 \| [Jugger]`, `[Jugger] +Live-Kommentar`, `[Jugger] Match 1 und 2` |
| M2 | Teil-Trenner `\|` mit oder ohne Leerzeichen. | `Falco Jugger\| 7. Kieler Nordderby 2023` |
| M3 | Ohne `\|` trennt das erste ` - ` nach dem Team-Trenner Teams und Turnier. | `Weserkraken vs. Kieler Orcas - 10. Kieler Nordderby` |
| M4 | Jahr optional. Ein Jahr ist eine eigenständige Zahl von 1900 bis 2099: davor ein Leerzeichen, danach ein Leerzeichen oder das Ende des Turnierteils. Gibt es mehrere, gilt die letzte. An ein Wort angehängte Zahlen gehören zum Namen. | `WCC2020+` → Turnier „WCC2020+“; `RitterSport2024` → Turnier „2. Nürnberg Open - RitterSport2024“, ohne Jahr |
| M5 | Text nach dem Jahr ist ein Zusatz und wird ignoriert. | `2024 Double Match`, `2023 1.Spieltag` |
| M6 | Ohne Jahr werden diese Zusätze am Ende entfernt: `Tag <n>`, `<n>. Spieltag`, `Double Match`, `Match <n>[ und <m>]`. | `19 Bayrische Meisterschaft Tag 2` → „19 Bayrische Meisterschaft“ |
| M7 | In Klammern dürfen mehrere Präfixe stehen, getrennt durch Komma oder Leerzeichen. | `(Finale, Maincam)` |
| M8 | `GRAND FINAL` darf Turnierkürzel und Jahr tragen. | `GRAND FINAL WCC 2023 Ninjas Almoradí vs Nómadas` |
| M9 | `und` trennt Präfixe. | `\| Halbfinale und Gruppenspiel 8. Württemberg Cup 2023` |
| M10 | Präfixe vor dem Turnier werden erst nach dem Abtrennen des Jahres entfernt. Bleibt kein Turniername übrig → `title_format`. | `A gegen B \| Finale 2025` → Turnier „Finale“ (wie bisher); `A gegen B \| Finale - 2025` → `title_format` |

Nicht erkannt wird `gegen` ohne Leerzeichen danach (`gegenLikedeeler`); solche Titel bleiben `title_format`.

Unverändert: Trenner `gegen`, `vs`, `vs.` mit Leerzeichen davor und danach, Groß-/Kleinschreibung genau so; Präfix-Muster wie in `importer.md`; mehrfache Leerzeichen werden ignoriert.

Bisherige Fehlerfälle, die damit gültig werden: `A gegen B | Cup 2025` (ohne `[Jugger]`), `A gegen B | Cup [Jugger]` (ohne Jahr), `A gegen B | Cup 25 [Jugger]` (Turnier „Cup 25“ ohne Jahr). Die Tests dazu werden umgedreht.

### Turnier zuordnen

- Mit Jahr: wie bisher (Name/Alias und Jahr von `start_date`).
- Ohne Jahr: alle Turniere mit passendem Name/Alias; davon das mit dem spätesten `start_date`, das nicht nach dem Upload-Datum des Videos liegt.
- Kein solches Turnier → `tournament_not_found` (Detail: Name und „ohne Jahr“). Zwei Turniere mit demselben spätesten `start_date` → `tournament_ambiguous`.

### Was die Regeln nicht lösen (Daten pflegen)

Diese Namen werden ausgelesen, brauchen aber einen Alias: `2. Nürnberg Open - RitterSport2024`, `19 Bayrische Meisterschaft` (statt „19. Bayerische“), `WCC2020+`, `Kieler Nordderby` ohne Nummer, Team `Rigor Mortis 2`.

## Nicht-Matches

Für alle Nicht-Matches gilt: `name` = vollständiger Videotitel, `video_link`, `upload_date`, `channel_link` wie bei Matches; Status `PENDING`. Teams werden nie verknüpft.

### Analyse (`analysis`)

- Neue Kategorie. Nur die regulären Felder, keine Zusatzfelder: kein Turnier, keine Teams.
- Der Titel wird nicht weiter ausgewertet.

### Tutorial

Keine eigene Kategorie. Aufteilung:

- **Pompfenbau** → `sparbuilding`. `weapon_type` (Pflicht) kommt aus dem Titel:

  | Wort im Titel | `weapon_type` |
  |---|---|
  | `Langpompfe`, `Langschwert` | `longsword` |
  | `Q-Tip`, `QTip` | `qtip` |
  | `Kette` | `chain` |
  | `Schild` | `shield` |
  | `Stab` | `staff` |
  | `Qwik`, `Kurzpompfe`, `Kurzschwert` | `qwik` |

  Beispiel: `Tutorial Pompfenbau | Langpompfe 2021[Jugger]` → `sparbuilding`, `longsword`.

  Kein Wort aus der Tabelle im Titel → `other`, kein Eintrag in der Fehlerliste. Mehrere verschiedene Waffen im Titel → ebenfalls `other`.
- **Alle anderen Tutorials** → `training`, keine Zusatzfelder.

### Highlights (`highlights`)

- Titel mit dem Wort `Highlight` oder `Highlights`.
- Turnier verknüpfen, wenn möglich; sonst ohne Turnier importieren. Kein Eintrag in der Fehlerliste.
- Turniername wie bei [Gesamtvideos](#sonstiges-other), zusätzlich ohne das Wort `Highlight`/`Highlights`; auch ohne `[Jugger]` im Titel (dann der ganze Titel). Beispiel: `JBB Qwik Highlights 2-2023` → Suche nach „JBB Qwik“ mit Jahr 2023, kein Treffer → ohne Turnier.

### Sonstiges (`other`)

Alle übrigen Titel: Trailer (`Trailer 2026 (Jugger Media Collective)`, `JUGGER DM 2023 FINALE [4K Trailer]`), kurze Clips und Shorts (`Alex pt 11`, `Aircatch Melis #jugger #skills`), Gesamtvideos eines Turniers oder einer Gruppe.

**Gesamtvideos eines Turniers** (Titel enthält `[Jugger]`, z. B. `Freiburg Derby 01-2025 [Jugger]`, `Gruppe 3 | 3. Rheinische Meisterschaft 2022 [Jugger]`):

- Turnier verknüpfen, wenn möglich; sonst ohne Turnier importieren. Kein Eintrag in der Fehlerliste.
- Turniername: Text vor `[Jugger]`; steht ein `|` darin, nur der Teil danach; Präfixe am Anfang entfernt.
- Jahr wie M4, zusätzlich in der Form `<Monat>-<Jahr>` (`05-2025`).
- Zuordnung wie bei Matches (mit und ohne Jahr). Kein oder kein eindeutiger Treffer → ohne Turnier.

## Datenmodell

- `VideoCategoriesEnum` bekommt `analysis` (Anzeige: „Analyse“ / „Analysis“).
- Validierung nach Kategorie:

  | category | Pflichtfelder zusätzlich | Turnier | Teams |
  |---|---|---|---|
  | ANALYSIS | – | nicht erlaubt | nicht erlaubt |
  | OTHER | – | **optional** (bisher nicht erlaubt) | nicht erlaubt |

  Übrige Kategorien unverändert.
- Betroffen bei der Umsetzung: Enum und Migration, `CATEGORY_RULES` (Backend), `videoRules.ts`, Übersetzungen und Kategoriefilter (Frontend), [datenmodell.md](datenmodell.md), [api.md](api.md) (Enum-Werte).

## Fehlerliste und Telegram

- `title_format` gibt es nur noch für Match-Kandidaten.
- Kopfzeile zählt „angelegt“ zusätzlich nach Kategorie, z. B. `angelegt 12 (match 9, analysis 1, other 2)`.
- Die Kategorie kann bei der Freigabe in der Pending-Übersicht korrigiert werden.

## Tests

- Alle bisherigen Titeltests ergeben dieselben Werte; die drei oben genannten Fehlerfälle werden zu gültigen Fällen.
- Die Titel aus `Matches.txt` und `other videos.txt` kommen als Beispieldateien in `importers/tests/fixtures/` und werden komplett geprüft (Kategorie; bei Matches Teams, Turnier und Jahr; bei `sparbuilding` die Waffe).
- Turnierzuordnung ohne Jahr: spätestes Turnier vor dem Upload, keins vorhanden, zwei am selben Tag.
- Gesamtvideo und Highlights: mit eindeutigem Turnier verknüpft, ohne Treffer ohne Turnier importiert.
- Pompfenbau-Tutorial: jede Waffe aus der Wortliste; keine oder mehrere Waffen → `other`.
- Backend: `analysis` ohne Turnier/Teams; `other` mit und ohne Turnier.

## Offene Fragen

Keine.
