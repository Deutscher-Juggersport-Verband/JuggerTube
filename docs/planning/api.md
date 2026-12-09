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
- Ratenbegrenzung: 60 Requests/Minute pro Key, 30 Requests/Minute pro IP ohne Key. Bei Überschreitung HTTP 429.
- Dokumentation: automatisch erzeugte OpenAPI-/Swagger-Seite.

Neue Entität `ApiKey`:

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
- Es gelten dieselben Validierungsregeln wie bei einzelnen Einträgen ([datenmodell.md](datenmodell.md)).

### Fehler und Duplikate

- Teilimport: Gültige Einträge werden gespeichert, ungültige nicht.
- Duplikate werden übersprungen. Duplikat = gleiches Merkmal wie oben (Video: `video_link`, Kanal: `channel_link`, Team: `name`, Turnier: `name` + `start_date`).
- Ein übersprungenes Team/Turnier/Kanal bleibt Verweisziel: Videos im selben Import werden mit dem bestehenden Eintrag verknüpft.
- Antwort enthält pro Eintrag das Ergebnis: angelegt, übersprungen (Duplikat) oder Fehler mit Grund. Einträge werden über ihre Position im Request zugeordnet.
- Kann ein im Import angelegtes Team/Turnier/Kanal nicht angelegt werden, schlagen Videos, die darauf verweisen, mit Fehler fehl (sofern der Eintrag nicht bereits existiert).
