# API

Status: festgelegt.

## Zweck

- REST-API für das eigene Frontend und für externe Skripte/Scraper.
- Massenimport: mehrere Entitäten in einem Request anlegen.
- Datenformat: ausschließlich JSON.

## Absicherung

| Zugriff | Absicherung |
|---|---|
| Lesen (freigegebene, nicht gelöschte Daten) | offen, ohne Authentifizierung |
| Video einreichen (einzeln) | offen, wie im Formular → `PENDING`; mit Key von MODERATOR/ADMIN → direkt `APPROVED` |
| Schreiben, Massenimport | **API-Key** |

### API-Keys

- MODERATOR und ADMIN können auf ihrer Kontoseite API-Keys erzeugen und widerrufen.
- Der Key wird nur einmal bei der Erzeugung angezeigt; in der DB wird nur sein Hash gespeichert.
- Übergabe per Header: `Authorization: Bearer <key>`.
- Ein Request mit Key hat die Rechte des zugehörigen Users.
- Nur ADMIN darf `auto_approve` bei einem Key setzen oder entfernen: in der Nutzerverwaltung (Liste aller API-Keys pro Person mit Schalter) und für eigene Keys zusätzlich auf der Kontoseite.
- Ratenbegrenzung: gilt nur für die Nutzung der API durch Scraper und Skripte, nicht für das eigene Frontend. Bei Überschreitung HTTP 429.

| Request | Grenze |
|---|---|
| mit API-Key | 60 Requests/Minute pro Key |
| ohne Key und ohne Session, schreibend (`POST`, `PUT`, `PATCH`, `DELETE`) | 30 Requests/Minute pro IP |
| ohne Key, lesend (`GET`) | keine Begrenzung |
| mit Session (eingeloggt im Frontend) | keine Begrenzung |
- Dokumentation: automatisch erzeugte OpenAPI-/Swagger-Seite.
- Die Zähler der Ratenbegrenzung liegen im Speicher des Backend-Prozesses (gleitendes Fenster von 60 Sekunden). Sie gelten pro Prozess und beginnen nach einem Neustart neu; bei mehreren Backend-Prozessen auf einen gemeinsamen Speicher (MySQL oder Redis) umstellen.
- Nutzerverwaltung: In der Zeile jeder Person öffnet ein Button „API-Keys (n)“ einen Dialog mit Name, erstellt am, zuletzt benutzt, Status und dem Schalter `auto_approve`.

Neue Entität `ApiKey` (ohne `is_deleted` und `updated_at`; ein Key wird über `revoked_at` ungültig, nicht gelöscht):

| Feld | Typ | P/O | Bemerkung |
|---|---|---|---|
| user_id | → User | P | Besitzer |
| name | string | P | Bezeichnung, z. B. Name des Skripts |
| key_hash | string | P | Hash des Keys |
| auto_approve | bool | P | Standard `false`; bei `true` werden importierte Videos direkt `APPROVED`; nur von ADMIN änderbar |
| last_used_at | datetime | O | |
| revoked_at | datetime | O | gesetzt = Key ungültig |
| created_at | datetime | P | |

## Massenimport

- Ein Request kann Videos, Teams, Turniere und Kanäle enthalten, insgesamt maximal 500 Einträge. Mehr → HTTP 400, nichts wird importiert.
- Videos erhalten Status `PENDING`, außer der verwendete Key hat `auto_approve = true` → `APPROVED` (dann `reviewed_by_id` = Besitzer des Keys, `reviewed_at` = Importzeitpunkt).
- Teams, Turniere und Kanäle können im selben Import mit angelegt werden. Videos verweisen auf sie über eindeutige Merkmale:
  - Kanal: `channel_link`
  - Team: `name`
  - Turnier: `name` + `start_date`
- Reihenfolge der Verarbeitung: Kanäle, Teams, Turniere, dann Videos.
- Teams und Turniere dürfen das Feld `aliases` (Liste von strings, optional) enthalten. Beim Überspringen eines Duplikats werden die Aliase des bestehenden Eintrags nicht verändert.
- `GET /api/videos/links`: nur MODERATOR/ADMIN (Session oder API-Key). Liefert die `video_link`-Werte aller nicht gelöschten Videos, alle Status (`PENDING`, `APPROVED`, `DECLINED`), ohne Paginierung: `{"items": ["https://…", …]}`. Zweck: Die Importer überspringen bereits vorhandene Videos (siehe [importer.md](importer.md)).
- Listen `GET /api/tournaments`, `GET /api/teams`, `GET /api/channels`: optional `q` (Teilstring im `name`; bei Turnieren und Teams auch in `aliases`) und `aliases=0` (Aliase nicht durchsuchen).
- Turniere mit einem Alias, der im selben Jahr schon von einem anderen Turnier verwendet wird, werden beim Import als `error` mit Code `alias_taken` gemeldet ([datenmodell.md](datenmodell.md), Aliase).
- `GET /api/channels/auto-import`: nur MODERATOR/ADMIN (Session oder API-Key). Nicht gelöschte Kanäle mit `auto_import = true`, ohne Paginierung, jeweils mit `youtube_channel_id` (aus `channel_link`): `{"items": [{"id": …, "name": …, "channel_link": …, "auto_import": true, "is_deleted": false, "youtube_channel_id": "UC…"}]}`. Zweck: `youtube_feed` liest so seine Kanalliste (siehe [importer.md](importer.md)).
- Die Auswahl-Endpunkte `GET /api/teams/options` und `GET /api/tournaments/options` liefern `aliases` mit (Grundlage für die Importer, siehe [importer.md](importer.md)).
- Es gelten dieselben Validierungsregeln wie bei einzelnen Einträgen ([datenmodell.md](datenmodell.md)).

### Format

`POST /api/import` mit je einer Liste pro Art; jede Liste ist optional. Videos verweisen über die Merkmale statt über IDs:

```json
{
  "channels": [{"name": "Jugger TV", "channel_link": "https://youtube.com/@tv"}],
  "teams": [{"name": "Pink Pain", "city": "Hamburg"}],
  "tournaments": [{"name": "DM", "city": "Berlin", "start_date": "2025-06-14", "end_date": "2025-06-15"}],
  "videos": [{
    "name": "Finale", "category": "match", "video_link": "https://youtu.be/x",
    "upload_date": "2025-06-20", "game_system": "stones",
    "channel_link": "https://youtube.com/@tv",
    "team_one": "Pink Pain", "team_two": "Rigor Mortis",
    "tournament": {"name": "DM", "start_date": "2025-06-14"}
  }]
}
```

Die Antwort hat dieselbe Struktur; jeder Eintrag wird über seine Position (`index`) in der jeweiligen Liste zugeordnet:

```json
{
  "channels": [{"index": 0, "result": "created", "id": 4}],
  "teams": [{"index": 0, "result": "skipped", "id": 2}],
  "tournaments": [],
  "videos": [{"index": 0, "result": "error", "errors": [{"field": "team_two", "code": "not_found", "message": "..."}]}]
}
```

### Fehler und Duplikate

- Teilimport: Gültige Einträge werden gespeichert, ungültige nicht.
- Duplikate werden übersprungen. Duplikat = gleiches Merkmal wie oben (Video: `video_link`, Kanal: `channel_link`, Team: `name`, Turnier: `name` + `start_date`) wie ein nicht gelöschter Eintrag. Gelöschte Einträge zählen nicht (siehe [datenmodell.md](datenmodell.md), Eindeutigkeit).
- Ein übersprungenes Team/Turnier/Kanal bleibt Verweisziel: Videos im selben Import werden mit dem bestehenden Eintrag verknüpft.
- Antwort enthält pro Eintrag das Ergebnis: angelegt, übersprungen (Duplikat) oder Fehler mit Grund. Einträge werden über ihre Position im Request zugeordnet.
- Kann ein im Import angelegtes Team/Turnier/Kanal nicht angelegt werden, schlagen Videos, die darauf verweisen, mit Fehler fehl (sofern der Eintrag nicht bereits existiert).
