# Datenmodell

Status: festgelegt.

## Allgemeine Regeln

- Alle Entitäten haben `id` (Primärschlüssel), `is_deleted`, `created_at`, `updated_at`.
- `is_deleted` ist ein Soft Delete. Gelöschte Einträge sind nur für ADMIN sichtbar und wiederherstellbar (siehe [rollen-und-rechte.md](rollen-und-rechte.md)).
- `created_at` / `updated_at` werden automatisch gesetzt.
- Die Listen `videos` bei Turnier und Kanal sind keine Spalten, sondern die Rückrelation von `Video.tournament_id` bzw. `Video.channel_id`.

Legende: **P** = Pflicht, **O** = optional, **B** = bedingt Pflicht (siehe Validierung), *(V)* = Vorschlag, noch nicht bestätigt.

## Tournament

| Feld | Typ | P/O | Bemerkung |
|---|---|---|---|
| name | string | P | |
| city | string | P | |
| start_date | date | P | |
| end_date | date | P | `end_date >= start_date` |
| jtr_link | url | O | Link zum Turnier auf jugger.org / JTR |

## Team

| Feld | Typ | P/O | Bemerkung |
|---|---|---|---|
| name | string | P | |
| city | string | O | |

Eindeutigkeit: nur `name` muss eindeutig sein

## Channel

| Feld | Typ | P/O | Bemerkung |
|---|---|---|---|
| name | string | P | |
| channel_link | url | P | eindeutig |

## Video

| Feld | Typ | P/O | Bemerkung |
|---|---|---|---|
| name | string | P | Videotitel |
| category | VideoCategoriesEnum | P | |
| video_link | url | P | eindeutig. Beliebige Plattform, YouTube ist Hauptquelle. Keine automatische Metadaten-Abfrage. |
| upload_date | date | P | Uploaddatum auf YouTube bzw. der Plattform |
| date_of_recording | date | O | |
| comment | text | O | Freitext |
| game_system | GameSystemTypesEnum | B | Pflicht bei MATCH, sonst leer |
| weapon_type | WeaponTypesEnum | B | Pflicht bei SPARBUILDING, sonst leer |
| topic | string | B | Freitext, Pflicht bei REPORTS, sonst leer |
| guests | text | O | Freitext |
| status | VideoStatusEnum | P | Angelegt von Gast/USER → `PENDING`; von MODERATOR/ADMIN → `APPROVED` |
| uploader_id | → User | O | leer, wenn anonym eingereicht |
| channel_id | → Channel | P | genau ein Kanal |
| tournament_id | → Tournament | B | Pflicht bei MATCH, optional bei AWARDS und HIGHLIGHTS, sonst leer |
| team_one_id | → Team | B | Pflicht bei MATCH, sonst leer |
| team_two_id | → Team | B | Pflicht bei MATCH, `!= team_one_id`, sonst leer |
| reviewed_by_id | → User | O | wer zuletzt freigegeben/abgelehnt hat; leer solange `PENDING` (kein Verlauf) |
| reviewed_at | datetime | O | wann zuletzt freigegeben/abgelehnt; leer solange `PENDING` |

### Validierung nach Kategorie

| category | Pflichtfelder zusätzlich | Turnier | Teams |
|---|---|---|---|
| MATCH | `game_system`, `tournament_id`, `team_one_id`, `team_two_id` (alle) | Pflicht | Pflicht (genau 2) |
| AWARDS | – | optional | nicht erlaubt |
| HIGHLIGHTS | – | optional | nicht erlaubt |
| REPORTS | `topic` | nicht erlaubt | nicht erlaubt |
| SPARBUILDING | `weapon_type` | nicht erlaubt | nicht erlaubt |
| OTHER, PODCAST, SONG, TRAINING | – | nicht erlaubt | nicht erlaubt |

- `game_system`, `weapon_type` und `topic` sind nur bei der Kategorie erlaubt, bei der sie Pflicht sind.
- Fehlt ein Pflichtfeld → HTTP 400 mit Angabe der fehlenden Felder.
- Felder, die für die Kategorie nicht erlaubt sind, werden ignoriert und als leer (`NULL`) gespeichert, kein Fehler.
- Wird die Kategorie eines bestehenden Videos geändert, werden nicht mehr erlaubte Felder geleert.

### Verknüpfte Entitäten beim Einreichen

- Kanal, Team und Turnier eines Videos müssen bereits existieren (nicht gelöscht).
- Nur MODERATOR und ADMIN dürfen fehlende Kanäle, Teams oder Turniere neu anlegen.
- Gast oder USER: Fehlt eine benötigte Entität, kann das Video nicht eingereicht werden.

### Review

- Von MODERATOR/ADMIN angelegte Videos sind direkt `APPROVED`; `reviewed_by_id` = anlegende Person, `reviewed_at` = Zeitpunkt des Anlegens.
- Beim Freigeben (`APPROVED`) oder Ablehnen (`DECLINED`) werden `reviewed_by_id` und `reviewed_at` gesetzt bzw. überschrieben. Kein Verlauf.
- Bearbeiten eines Videos ändert den Status nicht (ein `APPROVED`-Video bleibt `APPROVED`).
- Es gibt keinen Ablehnungsgrund.

## User

| Feld | Typ | P/O | Bemerkung |
|---|---|---|---|
| username | string | P | eindeutig, min. 3 Zeichen, kein `@` |
| email | string | P | eindeutig |
| password_hash | string | P | |
| password_reset_hash | string | O | nur während eines laufenden Resets gesetzt |
| name | string | O | Anzeigename |
| picture | Dateipfad | O | Profilbild, auf dem Server gespeichert (Details offen, siehe [user-accounts.md](user-accounts.md)) |
| role | UserRoleEnum | P | Standard `USER` |
| language | string | P | Sprache der Oberfläche/Mails: `de` oder `en`; bei Registrierung die aktuell aktive Sprache |
| email_verified_at | datetime | O | gesetzt, sobald die E-Mail bestätigt ist; ohne Wert kein Login |
| email_verification_expires_at | datetime | O | Ablauf des Bestätigungslinks (24 h) |
| email_verification_hash | string | O | Hash des Bestätigungs-Tokens |
| pending_email | string | O | neue, noch nicht bestätigte E-Mail-Adresse |
| password_reset_expires_at | datetime | O | Ablauf des Reset-Links |
| failed_login_attempts | int | P | Standard 0, Sperre nach 5 Versuchen |
| locked_until | datetime | O | Sperre für 2 h |

## ApiKey

Siehe [api.md](api.md).

## Enums

```
GameSystemTypesEnum: nrw, stones, sets
UserRoleEnum:        user, moderator, admin
VideoCategoriesEnum: awards, highlights, match, other, podcast, reports, song, sparbuilding, training
VideoStatusEnum:     pending, approved, declined
WeaponTypesEnum:     longsword, qtip, chain, shield, staff, qwik
```
