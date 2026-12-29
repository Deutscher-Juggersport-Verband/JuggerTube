# Importer (YouTube-Skripte)

Status: festgelegt.

## Zweck

Videos von festgelegten YouTube-Kanälen automatisch nach Juggertube importieren. Die Kategorie kommt aus dem Videotitel; bei Matches werden Teams und Turnier über den Titel zugeordnet. Match-Videos, die nicht zugeordnet werden können, werden als Fehlerliste an einen Telegram-Bot geschickt.

## Nicht Teil der Importer

- **Turniere und Teams** werden nicht per Skript importiert. Sie werden manuell gepflegt (Formulare oder `POST /api/import` mit einer selbst erstellten Datei).
- Grund: `turniere.jugger.org` blockiert automatisierte Zugriffe (Cloudflare-Prüfung, verschleierte Teamnamen). Ein Scraper dafür wird nicht gebaut.

## Aufbau

- Eigener Ordner `importers/` im Repository (neben `backend/` und `frontend/`), Python.
- Die Skripte greifen **nur über die API** auf Juggertube zu (kein Datenbankzugriff):
  - Lesen: `GET /api/teams/options`, `GET /api/tournaments/options` (inkl. `aliases`, siehe [datenmodell.md](datenmodell.md)).
  - Schreiben: ausschließlich `POST /api/import` mit API-Key (siehe [api.md](api.md)).
- API-Key: Key einer MODERATOR-/ADMIN-Person **ohne** `auto_approve`. Importierte Videos landen dadurch als `PENDING` in der Pending-Übersicht.
- Nicht `POST /api/videos` verwenden: Ein einzelnes Video per Key von MODERATOR/ADMIN wird direkt `APPROVED`.
- Höchstens 500 Einträge pro Import-Request; größere Mengen in mehreren Requests. Höchstens 60 Requests/Minute (Grenze pro Key).
- Eigenes Docker-Image für die Importer. Aufruf auf dem Server per Cron, z. B. `docker compose run --rm importer python -m importers.youtube_feed`. Lokal manuell ausführbar.

## Skripte

| Skript | Ausführung | Quelle | Zweck |
|---|---|---|---|
| `youtube_history` | einmalig, manuell | YouTube Data API v3 | alle bisherigen Videos der Kanäle importieren; legt die Kanäle an |
| `youtube_feed` | per Cron, täglich | RSS-Feed des Kanals, ersatzweise YouTube Data API v3 | neue Videos importieren |

### Bereits vorhandene Videos

- Vor der Zuordnung holt jedes Skript alle vorhandenen `video_link`-Werte über `GET /api/videos/links` (siehe [api.md](api.md)).
- Aus jedem Link wird die YouTube-Video-ID gelesen (Hosts `youtube.com`, `www.youtube.com`, `m.youtube.com`, `youtu.be`). Links anderer Plattformen werden ignoriert.
- Videos, deren ID schon vorhanden ist, werden still übersprungen: keine Zuordnung, kein Import, kein Eintrag in der Fehlerliste. Sie zählen in der Kopfzeile als „übersprungen“.

### `youtube_history`

Aufruf: `python -m importers.youtube_history --channel <Kanal-ID> [--channel <Kanal-ID> …]`. Ohne `--channel` nimmt das Skript alle Kanäle mit täglichem Import (siehe Kanäle).

1. Für jeden Kanal per `channels.list` (`part=snippet,contentDetails`) Name und Upload-Playlist holen.
2. Kanäle per Import anlegen (`channels`: `name` = Kanalname auf YouTube, `channel_link` = `https://www.youtube.com/channel/<Kanal-ID>`). Bestehende Kanäle werden vom Import übersprungen.
3. Alle Videos der Upload-Playlist per `playlistItems.list` holen (50 pro Seite, alle Seiten).
4. Titel auswerten, zuordnen und importieren (siehe unten).
5. Fehlerliste an Telegram schicken.

- Kann ohne Schaden erneut laufen: Bereits vorhandene Videos überspringt der Import (Duplikat über `video_link`).

### `youtube_feed`

1. Die Kanäle mit täglichem Import über `GET /api/channels/auto-import` holen (siehe Kanäle).
2. Für jeden Kanal den RSS-Feed `https://www.youtube.com/feeds/videos.xml?channel_id=<Kanal-ID>` lesen (die letzten 15 Videos, kein API-Key nötig).
   - Netzwerkfehler und HTTP 500/502/503/504 werden bis zu dreimal wiederholt.
   - Scheitert der Feed trotzdem und ist `YOUTUBE_API_KEY` gesetzt, holt das Skript für diesen und alle weiteren Kanäle des Laufs die neuesten 15 Uploads über die Data API; der Bericht enthält dann einen Hinweis. Ohne Key bricht der Lauf ab.
3. Titel auswerten, zuordnen und importieren (siehe unten). Kanäle legt dieses Skript nicht an.
4. Fehlerliste an Telegram schicken (mit der Zahl der Kanäle mit täglichem Import).

## Kanäle

Welche Kanäle `youtube_feed` täglich importiert, steht in der Datenbank: Feld `auto_import` des Kanals („Täglich importieren“ im Kanal-Formular, MODERATOR/ADMIN). Einschalten geht nur bei einem Kanal-Link der Form `https://www.youtube.com/channel/<Kanal-ID>`, denn darüber ordnet der Import die Videos zu und daraus liest `GET /api/channels/auto-import` die Kanal-ID (`youtube_channel_id`). Neuer Kanal: zuerst `youtube_history --channel <Kanal-ID>` (legt den Kanal mit diesem Link an), dann „Täglich importieren“ einschalten.

Bis Dezember 2026 kamen die Kanal-IDs aus der Umgebungsvariable `YOUTUBE_CHANNEL_IDS`; die Migration `d7a3c91e5b20` schaltet `auto_import` für diese drei Kanäle ein:

| Kanal-ID | Name auf YouTube |
|---|---|
| `UCIp0Z0R5BNYoRTFG-1s5Y9g` | Jugger Media |
| `UC1EXd2J8aqwiKC64yvIMKGQ` | Watch JUGGER |
| `UCvdd5RoFdmzJhBTeesXZ6og` | Jugger Basel |

## Einordnung eines Videos

Jeder Titel wird der Reihe nach geprüft (`importers/categories.py`); die erste passende Regel gilt. Groß-/Kleinschreibung der Schlüsselwörter ist egal. Die Einordnung gilt für alle Kanäle gleich.

| # | Regel | Kategorie | Beispiel |
|---|---|---|---|
| 1 | Titel beginnt mit `Analyse` (auch `Analyse in English`) | `analysis` | `Analyse: Cranium gegen WTF 9. Kieler Nordderby 2025 [Jugger]` |
| 2 | Titel beginnt mit `Tutorial` und enthält `Pompfenbau` | `sparbuilding` (Waffe aus dem Titel) | `Tutorial Pompfenbau \| Langpompfe 2021[Jugger]` |
| 3 | Titel beginnt mit `Tutorial` (sonst) | `training` | `Tutorial Laufwege` |
| 4 | Titel enthält das Wort `Highlight` oder `Highlights` | `highlights` | `JBB Qwik Highlights 2-2023` |
| 5 | Match-Kandidat: Titel enthält `gegen` (auch direkt vor einem Wort) oder das Wort `vs` (auch `Vs`, `VS`) **und** `\|`, `[Jugger]` oder ` - ` | `match` (siehe [Match-Titel auswerten](#match-titel-auswerten)) | `Schatten gegen HaWu GT \| 3. Darmstädter Meisterschaft 2026` |
| 6 | alles andere | `other` | `Alex pt 11`, `manu vs luca`, `Freiburg Derby 2024 [Jugger]` |

- Ein Match-Kandidat, der nicht zu den Match-Regeln passt, bleibt ein Fehler `title_format` in der Fehlerliste und wird nicht als `other` importiert. So fallen Tippfehler auf (z. B. `Leipziger Partyhände gegenLikedeeler | …`).
- Kurze Clips mit `vs`/`gegen` ohne `|`, `[Jugger]` und ` - ` (`manu vs luca`, `Mael gegen Alle`) sind keine Match-Kandidaten und werden `other`.

### Pompfenbau-Tutorials (`sparbuilding`)

`weapon_type` (Pflicht) kommt aus dem Titel:

| Wort im Titel (auch Mehrzahl) | `weapon_type` |
|---|---|
| `Langpompfe`, `Langschwert` | `longsword` |
| `Q-Tip`, `QTip` | `qtip` |
| `Kette` | `chain` |
| `Schild` | `shield` |
| `Stab` | `staff` |
| `Qwik`, `Kurzpompfe`, `Kurzschwert` | `qwik` |

Keine oder mehrere verschiedene Waffen im Titel → `other`, kein Eintrag in der Fehlerliste.

### Turnier bei `other` und `highlights`

Gesamtvideos eines Turniers oder einer Gruppe (`other` mit `[Jugger]` im Titel, z. B. `Freiburg Derby 01-2025 [Jugger]`, `Gruppe 3 | 3. Rheinische Meisterschaft 2022 [Jugger]`) und Highlights werden mit einem Turnier verknüpft, wenn es eindeutig gefunden wird; sonst ohne Turnier importiert, kein Eintrag in der Fehlerliste.

- Turniername: Text vor `[Jugger]`; steht ein `|` darin, nur der Teil danach; Präfixe am Anfang entfernt.
- Highlights: zusätzlich ohne das Wort `Highlight`/`Highlights`; `[Jugger]` ist nicht nötig (dann der ganze Titel). Beispiel: `JBB Qwik Highlights 2-2023` → Suche nach „JBB Qwik“ mit Jahr 2023.
- Jahr wie bei Matches, zusätzlich in der Form `<Monat>-<Jahr>` (`05-2025`).
- Zuordnung wie bei Matches, mit und ohne Jahr (siehe [Turniere](#turniere)).
- `other` ohne `[Jugger]` (Clips, Trailer) wird ohne Turnier importiert.

## Match-Titel auswerten

Aufbau:

```text
[<Präfixe> ]<Team A> <Trenner> <Team B>[ <Präfixe>] <Teil-Trenner> [<Präfixe> ]<Turnier>[ <Jahr>][ <Zusatz>][<Endung>][ <Rest>]
```

Beispiele:

```text
Nexus gegen Anima Equorum | Gussis Rauferei 2026 [Jugger]
HALBFINALE Eclipse gegen Rigor Mortis | 27. Deutsche Meisterschaft 2026 [Jugger]
DUAL CAM Anima Equorum gegen Schergen von Monasteria | 27. Deutsche Meisterschaft 2026 [Jugger]
Micks-Team gegen Fischkoppkrieger (Finale, Maincam) | 9. Hanseatic Jugger Cup [Jugger]
Weserkraken vs. Kieler Orcas - 10. Kieler Nordderby
Rigor Mortis gegen Beast Pirates | 8. Leipziger Juggernächte 2024 Double Match [Jugger]
```

- Präfix: optional, erkannt über Muster im Code (`PREFIXES` in `importers/titles.py`), Groß-/Kleinschreibung egal, Nummern/Platzbereiche beliebig: Kameras (`DUAL CAM`, `MAINCAM`, `SIDECAM`, `MULTICAM`), Runden (`FINALE`, `KLEINES FINALE`, `HALBFINALE`, `VIERTELFINALE 9-16`, `SEMI FINAL`, `QUARTERFINAL`, `WCC GRAND FINAL`, `GRAND FINAL WCC 2023`), Kürzel mit Nummer (`F 3-4`, `HF 9`, `VF 9-16`, `QF 1-8`, `PL 9-16`, `Platz 11-12`, `RANK 5`), `SPIEL UM PLATZ 3`, `Spiel um den 5 Platz`, Gruppen (`Gruppenphase`, `Gruppenspiel`, `Vorgruppe`, `KO-Gruppe`, `Powergruppe`, `Gruppe Samstag`), `Round Robin`, `Relegation 1-8`, `Re-Relegation`, `KO-Match`, `Repechage`, `Seeding`. Jedes Präfix darf in Klammern stehen, auch mehrere in einer Klammer, getrennt durch Komma oder Leerzeichen (`(Finale, Maincam)`); nur in Klammern zusätzlich ein reiner Bereich (`(5-6)`), Wochentage (`(Samstag)`), `(unv)`/`(unvollständig)`, `(Q8)` (beliebige Nummer) und `(Platzierung)`.
- Präfixe stehen am Anfang der Teams, am Ende der Teams (nach Team B) oder direkt nach dem Teil-Trenner vor dem Turnier, auch mehrere hintereinander (z. B. `DUAL CAM FINALE`, `(QF 1-8) (unv)`, `Halbfinale und Gruppenspiel`), getrennt durch Leerzeichen, `und` oder `-`, `–`, `:`, `,`. Sie werden für die Zuordnung entfernt. Ein Präfix-Wort mitten in einem Namen oder am Ende von Team A bleibt erhalten.
- Trenner zwischen den Teams: `gegen`, `vs` oder `vs.` (auch `Vs`, `Vs.`, `VS`, `VS.`), mit Leerzeichen davor und danach. `gegen` direkt vor einem Namen (`gegenLikedeeler`) wird nicht erkannt → `title_format`.
- Teil-Trenner: `|`, mit oder ohne Leerzeichen. Ohne `|` trennt das erste ` - ` nach dem Team-Trenner Teams und Turnier.
- Endung optional: `[Jugger]`, `| [Jugger]`, `| Jugger` oder keine. Text nach `[Jugger]` wird ignoriert (`[Jugger] +Live-Kommentar`). Statt `[Jugger]` gilt überall auch `[JUGGER]`, ebenso bei der Einordnung und bei Gesamtvideos.
- `<Jahr>`: optional. Eine eigenständige Zahl von 1900 bis 2099 (davor ein Leerzeichen, danach ein Leerzeichen oder das Ende des Turnierteils); gibt es mehrere, gilt die letzte. An ein Wort angehängte Zahlen gehören zum Namen (`WCC2020+`, `RitterSport2024`).
- `<Zusatz>`: Text nach dem Jahr wird ignoriert (`2024 Double Match`, `2023 1.Spieltag`). Ohne Jahr werden diese Zusätze am Ende entfernt: `Tag <n>`, `<n>. Spieltag`, `Double Match`, `Match <n>[ und <m>]`.
- Präfixe vor dem Turnier werden erst nach dem Abtrennen des Jahres entfernt (`A gegen B | Finale 2025` → Turnier „Finale“). Bleibt kein Turniername übrig (`A gegen B | Finale - 2025`) → `title_format`.
- Mehrfache Leerzeichen werden ignoriert.
- Passt ein Match-Kandidat nicht zu diesem Aufbau → Fehler `title_format`.

## Zuordnung

### Normalisierung

Vor jedem Vergleich werden beide Seiten gleich normalisiert:

1. Unicode NFKC, Kleinschreibung (`casefold`)
2. `ä`→`ae`, `ö`→`oe`, `ü`→`ue`, `ß`→`ss`
3. Satzzeichen (`-`, `.`, `!`, `'`, `"`, `,`, `:`) durch Leerzeichen ersetzen
4. mehrfache Leerzeichen zu einem zusammenfassen, außen abschneiden

### Teams

- Ein Team passt, wenn der normalisierte Name aus dem Titel gleich dem normalisierten `name` **oder** einem normalisierten Eintrag in `aliases` ist.
- Kein Treffer → Fehler `team_not_found` (mit Name aus dem Titel).
- Mehrere Treffer → Fehler `team_ambiguous`.

### Turniere

- Ein Turnier passt, wenn der normalisierte Turniername aus dem Titel gleich dem normalisierten `name` **oder** einem normalisierten Eintrag in `aliases` ist **und** `<Jahr>` gleich dem Jahr von `start_date` ist.
- Ohne `<Jahr>`: von allen Turnieren mit passendem Name/Alias das mit dem spätesten `start_date`, das nicht nach dem Upload-Datum des Videos liegt.
- Kein Treffer → Fehler `tournament_not_found` (mit Name und Jahr bzw. „ohne Jahr“).
- Mehrere Treffer (ohne Jahr: mehrere mit demselben spätesten `start_date`) → Fehler `tournament_ambiguous`.
- Aliase von Turnieren werden ohne Jahr gepflegt (z. B. `WCC` für „World Club Championship Dresden“); das Jahr kommt immer aus `start_date`.

## Felder des importierten Videos

Alle Kategorien:

| Feld | Wert |
|---|---|
| `name` | vollständiger Videotitel |
| `category` | aus der [Einordnung](#einordnung-eines-videos) |
| `video_link` | `https://www.youtube.com/watch?v=<Video-ID>` |
| `upload_date` | Veröffentlichungsdatum auf YouTube (Datum in UTC) |
| `channel_link` | `https://www.youtube.com/channel/<Kanal-ID>` |
| übrige Felder | leer, außer: |

| Kategorie | zusätzliche Felder |
|---|---|
| `match` | `game_system` = `sets`; `team_one` / `team_two` = `name` des zugeordneten Teams (nicht der Text aus dem Titel); `tournament` = `name` + `start_date` des zugeordneten Turniers. `date_of_recording` setzt die Import-API auf das `start_date` des Turniers |
| `sparbuilding` | `weapon_type` aus dem Titel |
| `highlights`, `other` | `tournament` = `name` + `start_date`, nur wenn eindeutig gefunden |
| `analysis`, `training` | – (keine Teams, kein Turnier) |

- Status: `PENDING` (Key ohne `auto_approve`).
- Bereits vorhandene Videos (alle Status) werden schon vor der Zuordnung übersprungen (siehe [Bereits vorhandene Videos](#bereits-vorhandene-videos)). Duplikate, die der Import trotzdem meldet (`skipped`), erscheinen nicht in der Fehlerliste.

## Fehlerliste und Telegram

- Jeder Lauf schickt eine Nachricht, auch wenn es keine Fehler gab (dann nur die Kopfzeile mit dem Hinweis „keine Fehler“).
- Die Nachricht enthält **alle** Videos, die nicht importiert werden konnten. Bereits gemeldete Videos werden bei jedem Lauf erneut gemeldet (kein gespeicherter Zustand).
- Inhalt pro Video: Titel, Link, Grund (`title_format`, `team_not_found`, `team_ambiguous`, `tournament_not_found`, `tournament_ambiguous` oder Fehler aus der Import-Antwort, z. B. Kanal fehlt). Die Gründe aus der Zuordnung gibt es nur für Match-Kandidaten.
- Kopfzeile: Skriptname, Zeitpunkt, Anzahl angelegt (zusätzlich nach Kategorie, z. B. `Angelegt: 12 (analysis 1, match 9, other 2)`) / übersprungen / fehlerhaft.
- Die Kategorie kann bei der Freigabe in der Pending-Übersicht korrigiert werden.
- Versand über die Telegram-Bot-API (`sendMessage`), Nur-Text. Nachrichten über 4096 Zeichen werden auf mehrere Nachrichten aufgeteilt.
- Bricht ein Lauf ganz ab (z. B. API nicht erreichbar, ungültiger Key), wird das ebenfalls per Telegram gemeldet; das Skript endet mit Exit-Code ungleich 0.
- Die Fehlerliste wird zusätzlich auf der Konsole ausgegeben.

## Konfiguration (Umgebungsvariablen)

| Variable | Pflicht | Zweck |
|---|---|---|
| `JT_API_URL` | ja | Basis-URL der API, z. B. `https://juggertube.example/api` |
| `JT_API_KEY` | ja | API-Key (MODERATOR/ADMIN, ohne `auto_approve`) |
| `YOUTUBE_API_KEY` | nur `youtube_history` | Key für die YouTube Data API v3 |
| `TELEGRAM_BOT_TOKEN` | ja | Token des Telegram-Bots |
| `TELEGRAM_CHAT_ID` | ja | Chat, an den die Fehlerliste geht |

Alle Variablen kommen in `.env.example` (ohne echte Werte).

## Festlegungen bei der Umsetzung (Meilenstein 9)

- Trenner (`gegen`, `vs`, `vs.`, `Vs`, `Vs.`, `VS`, `VS.`) werden wie oben geschrieben erkannt (Groß-/Kleinschreibung genau so); Präfixe unabhängig von Groß-/Kleinschreibung. Die Regeln zu `[Jugger]` und Jahr wurden in Meilenstein 11 gelockert (siehe [Match-Titel auswerten](#match-titel-auswerten)).
- Upload-Datum bei `youtube_history`: `contentDetails.videoPublishedAt` (Veröffentlichung des Videos), nicht das Datum der Aufnahme in die Playlist.
- Kann `youtube_history` einen Kanal nicht anlegen, steht der Kanal mit dem Grund ebenfalls in der Fehlerliste.
- Ratenbegrenzung: Bei HTTP 429 wartet das Skript so lange wie `Retry-After` angibt und versucht es bis zu fünfmal erneut; danach Abbruch.
- Bricht ein Lauf ab, enthält die Telegram-Nachricht „ABBRUCH“, den Grund und die Zahlen bis dahin. Exit-Code 1, bei fehlender Konfiguration 2; scheitert der Telegram-Versand, ebenfalls 1.
- Die Nachricht ist deutsch, Zeitpunkt in UTC.
- Ausführung über den Compose-Service `importer` (Profil `importer`, startet nicht mit `docker compose up`); Standard für `JT_API_URL` im Compose-Netz: `http://backend:5000/api`.

## Festlegungen bei der Umsetzung (Meilenstein 11)

- `gegen` zählt für die Einordnung als Match-Kandidat auch ohne Leerzeichen (`gegenLikedeeler`), damit solche Tippfehler als `title_format` gemeldet und nicht als `other` importiert werden.
- Waffen werden nur als ganze Wörter erkannt (`Stab`, nicht `Stabilität`).
- Ohne Upload-Datum (nur in Tests) gilt bei Turnieren ohne Jahr das späteste Turnier.
- Beispieldaten: ein Analyse-Video, am Ende der Liste, damit sich die Beispiel-Links der übrigen Videos nicht ändern.

## Tests

- pytest im Ordner `importers/`, läuft in der CI mit.
- Titel auswerten: alle Beispiele aus diesem Dokument und Fehlerfälle.
- Einordnung: Beispieltitel aus echten Fehlerlisten als feste Dateien (`importers/tests/fixtures/titles_matches.tsv`, `titles_other.tsv`) mit erwarteter Kategorie, Teams, Turnier, Jahr bzw. Waffe und Turnier-Suche.
- Turnier ohne Jahr: spätestes Turnier vor dem Upload, keins vorhanden, zwei am selben Tag; Gesamtvideo und Highlights mit und ohne Treffer.
- Normalisierung und Zuordnung inkl. Aliase, Jahr und mehrdeutiger Treffer.
- Überspringen vorhandener Videos (Video-ID aus verschiedenen YouTube-Linkformen).
- Telegram-Nachricht auch ohne Fehler.
- Import und Telegram: HTTP-Aufrufe gemockt (Aufteilung in 500er-Pakete, Aufteilung langer Nachrichten, Fehler der Import-Antwort in der Fehlerliste).
- YouTube: Antworten von Data API und RSS-Feed als feste Beispieldateien.
