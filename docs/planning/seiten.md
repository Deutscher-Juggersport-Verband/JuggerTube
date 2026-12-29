# Seiten (Frontend)

Status: festgelegt.

## Allgemein

- Gäste und USER sehen nur Videos mit Status `APPROVED` und nur Entitäten mit `is_deleted = false`.
- Navigationsleiste: Sprachumschalter, oben rechts Profilbild bzw. Platzhalter (eingeloggt) – siehe [user-accounts.md](user-accounts.md).

## Sprache

- Sprachen: Deutsch (`de`) und Englisch (`en`).
- Standardsprache: Browsersprache, falls `de` oder `en`, sonst Englisch.
- Wechsel über einen Umschalter in der Navigationsleiste.
- Eingeloggt: gewählte Sprache wird in `User.language` gespeichert und hat Vorrang vor der Browsersprache.
- Gast: gewählte Sprache wird im Browser gespeichert (Cookie oder localStorage).
- Übersetzt werden nur Oberflächentexte, dazu zählen auch die angezeigten Enum-Werte (Kategorien, Waffentypen, Spielsysteme, Status, Rollen). Inhalte (Videotitel, Kanal-, Team-, Turniernamen, Kommentare) sowie die Rechtstexte (Impressum, Datenschutz) werden nicht übersetzt.

## Seitenübersicht

| Seite | Zugriff | Zweck |
|---|---|---|
| Startseite | alle | Videoliste mit Suche, Filter, Sortierung, Paginierung; darüber Hinweis auf die Initiative von Verband und Jugger Media Kollektiv |
| Videodetailseite | alle | alle Informationen zum Video, Einbettung bei YouTube |
| Video einreichen | alle | Formular; Gast/USER → `PENDING`, MODERATOR/ADMIN → `APPROVED` |
| Entität anlegen/bearbeiten | MODERATOR, ADMIN | Formulare für Tournament, Team, Channel, Video |
| Pending-Übersicht | MODERATOR, ADMIN | alle Videos mit Status `PENDING`, freigeben/ablehnen |
| Declined-Übersicht | MODERATOR, ADMIN | alle Videos mit Status `DECLINED`, aufgebaut wie die Pending-Übersicht |
| Turniere (Liste) | MODERATOR, ADMIN | alle nicht gelöschten Turniere, bearbeiten/löschen |
| Teams (Liste) | MODERATOR, ADMIN | alle nicht gelöschten Teams, bearbeiten/löschen |
| Kanäle (Liste) | MODERATOR, ADMIN | alle nicht gelöschten Kanäle, bearbeiten/löschen |
| Registrierung | Gäste | |
| Login | Gäste | inkl. Link „Passwort vergessen“ und „Bestätigungsmail erneut senden“ |
| Passwort zurücksetzen | Gäste | Mail anfordern + neues Passwort setzen |
| Kontoseite | eingeloggt | eigene Kontodaten bearbeiten; eigene eingereichte Videos mit Status; Account löschen |
| Kontoseite: API-Keys | MODERATOR, ADMIN | eigene API-Keys erzeugen und widerrufen; ADMIN zusätzlich `auto_approve` für eigene Keys (siehe [api.md](api.md)) |
| Admin: Nutzerverwaltung | ADMIN | Rollen vergeben; Konten löschen; API-Keys pro Person einsehen und `auto_approve` schalten |
| Admin: Gelöschte Einträge | ADMIN | eigene Seite: gelöschte Turniere, Teams, Kanäle, Videos und Nutzerkonten sehen und wiederherstellen |
| Admin: Datenexport | ADMIN | Datenbank als ZIP mit einer CSV pro Tabelle herunterladen |
| Über uns (`/ueber-uns`) | alle | wer hinter Juggertube steht, Links zu Verband, YouTube-Kanal und Patreon des Jugger Media Kollektivs; in Navigation und Seitenfuß verlinkt |
| Impressum (`/impressum`) | alle | Anbieterkennzeichnung; im Seitenfuß verlinkt |
| Datenschutz (`/datenschutz`) | alle | Datenschutzerklärung (`frontend/src/legal/datenschutz.html`); im Seitenfuß verlinkt |

Listenseiten für Turniere, Teams und Kanäle gibt es vorerst nur für MODERATOR und ADMIN (Verwaltung); öffentliche Seiten dafür gibt es nicht.

## Listenseiten Turniere, Teams, Kanäle

- Zugriff: MODERATOR, ADMIN.
- Inhalt: alle nicht gelöschten Einträge; pro Eintrag Links „Bearbeiten“ und „Löschen“ (Soft Delete); Button „Neu anlegen“.
- Spalten: Turnier: `name`, `city`, `start_date`, `end_date`; Team: `name`, `city`; Kanal: `name`, `channel_link`.
- Sortierung: Turniere nach `start_date` absteigend, Teams und Kanäle nach `name` aufsteigend.
- Paginierung: 20 pro Seite, Seite in der URL.
- Suche: Suchfeld „Suche nach Name“ (Teilstring, Groß-/Kleinschreibung egal). Bei Turnieren und Teams zusätzlich die Checkbox „Auch Aliase durchsuchen“ (Standard: an); passt dann nur ein Alias, steht unter dem Namen „Gefunden über Alias „…““. Suche in der URL (`?q=…`, `aliases=0` bei abgewählter Checkbox); eine neue Suche beginnt bei Seite 1.
- Formulare für Turnier und Team: zusätzliches Feld „Aliase“ (`aliases`), ein Alias pro Zeile. In den Listen wird es nicht angezeigt.

## Pending- und Declined-Übersicht

- Gleicher Aufbau: Liste der Videos mit dem jeweiligen Status, Paginierung.
- Pending-Übersicht: Freigeben (`APPROVED`) oder Ablehnen (`DECLINED`).
- Declined-Übersicht: Freigeben (`APPROVED`) möglich.
- In beiden Übersichten gibt es pro Video den Link „Bearbeiten“; Löschen ist auf der Bearbeiten-Seite möglich. Ab der Videodetailseite (Meilenstein 6) zusätzlich dort.
- Beim Freigeben/Ablehnen werden `reviewed_by_id` und `reviewed_at` gesetzt (siehe [datenmodell.md](datenmodell.md)).

## Admin: Nutzerverwaltung

- Zugriff: ADMIN.
- Inhalt: alle nicht gelöschten Nutzerkonten, auch unbestätigte (gekennzeichnet). Gelöschte Konten stehen nur unter „Gelöschte Einträge“.
- Spalten: `username`, `email`, `name`, Rolle, registriert am (`created_at`); sortiert nach `username` aufsteigend.
- Rolle pro Konto änderbar; Regeln siehe [rollen-und-rechte.md](rollen-und-rechte.md).
- Button „Löschen“ pro Konto (nicht bei ADMINs) mit Bestätigungsdialog; Soft Delete, das Konto erscheint danach unter „Gelöschte Einträge“.
- Keine Suche (vorerst). Paginierung: 20 pro Seite, Seite in der URL.

## Admin: Gelöschte Einträge

- Zugriff: ADMIN.
- Ein Tab pro Art: Turniere, Teams, Kanäle, Videos, Nutzerkonten. Tab und Seite stehen in der URL.
- Sortierung: zuletzt geändert (= gelöscht) zuerst.
- Pro Eintrag „Wiederherstellen“. Eindeutigkeitsprüfung und Ablehnung bei Konflikt siehe [datenmodell.md](datenmodell.md).
- Ein Video wird auch dann wiederhergestellt, wenn sein Kanal, Team oder Turnier gelöscht ist; die Verweise und der Status bleiben unverändert.

## Admin: Datenexport

- Zugriff: ADMIN. Seite `/admin/export`, Download über `GET /api/admin/export`.
- ZIP `juggertube-export-<Datum>.zip` mit `videos.csv`, `tournaments.csv`, `teams.csv`, `channels.csv`, `users.csv`, `api_keys.csv`; gelöschte Einträge sind enthalten (`is_deleted`).
- `videos.csv` enthält neben den IDs die Namen von Kanal, Turnier und Teams.
- Nicht enthalten: Passwort-, Token- und Key-Hashes, Sessions, Felder der Login-Sperre. Die Spalten sind in `backend/app/csv_export.py` ausdrücklich aufgezählt.
- Format: UTF-8 mit BOM, Komma als Trennzeichen, Datum/Zeit nach ISO 8601 in UTC, Wahrheitswerte `true`/`false`, Aliase als JSON-Liste.

## Startseite

### Suche und Filter

| Feld | Eingabe | Logik |
|---|---|---|
| Name | Freitext | Teilstring-Suche im Videotitel (`Video.name`) |
| Team | Auswahl aus durchsuchbarer Liste aller Teams (Suche auch in Aliasen) | `Video.team_one_id` **oder** `Video.team_two_id` |
| Turnier | Auswahl aus durchsuchbarer Liste aller Turniere (Suche auch in Aliasen) | `Video.tournament_id` |
| Kategorie | Auswahl (Dropdown) | `VideoCategoriesEnum` |
| Kanal | Auswahl aus durchsuchbarer Liste aller Kanäle | `Video.channel_id` |

Mehrere Filter werden mit UND kombiniert. Groß-/Kleinschreibung wird ignoriert.

- Die Startseite zeigt für alle Rollen nur Videos mit Status `APPROVED`; `PENDING` und `DECLINED` erscheinen nur in den eigenen Übersichten.
- Verweist ein Video auf einen gelöschten Kanal, ein gelöschtes Team oder Turnier, wird dessen Name weiter angezeigt (Liste und Detailseite). In den Auswahllisten der Kanal-, Team- und Turnierfilter stehen nur nicht gelöschte Einträge. Die API versteht zusätzlich die Teilstring-Filter `team` und `tournament`, die auch gelöschte Teams und Turniere finden.
- Darstellung: Raster aus Karten mit YouTube-Vorschaubild (andere Plattformen: Platzhalter), Titel, Kategorie, Kanal, Teams bzw. Turnier und Datum; Klick führt zur Videodetailseite.

### Sortierung

Standard: **JuggerTube: Neueste zuerst**.

| Option | Feld | Richtung |
|---|---|---|
| Name A-Z | `Video.name` | aufsteigend |
| Name Z-A | `Video.name` | absteigend |
| Aufnahme: Neueste zuerst | `date_of_recording` | absteigend, Videos ohne Datum am Ende |
| Aufnahme: Älteste zuerst | `date_of_recording` | aufsteigend, Videos ohne Datum am Ende |
| Upload: Neueste zuerst | `upload_date` | absteigend |
| JuggerTube: Neueste zuerst | `created_at` | absteigend |

### Paginierung

- 20 Videos pro Seite, klassische Seitennavigation.
- Gleiche Paginierung (20 pro Seite) für: Pending- und Declined-Übersicht, Listenseiten für Turniere, Teams und Kanäle, Nutzerverwaltung, gelöschte Einträge, eigene Einreichungen auf der Kontoseite.
- Paginierung gilt für das gefilterte und sortierte Ergebnis.
- Suche, Filter, Sortierung und Seite stehen in der URL (Query-Parameter), damit Links teilbar sind und der Zurück-Button funktioniert.

## Videodetailseite

- Zeigt alle Informationen zum Video.
- Nur für MODERATOR/ADMIN sichtbar: `status`, `uploader_id`, `reviewed_by_id`, `reviewed_at`, `created_at`.
- YouTube-Video (`video_link` mit Host `youtube.com`, `www.youtube.com`, `m.youtube.com` oder `youtu.be`): wird eingebettet.
- Andere Plattformen: nur Link, keine Einbettung.

## Video einreichen

- Kanal, Teams und Turnier werden aus bestehenden Einträgen gewählt (durchsuchbare Auswahlliste: Tippen filtert die Liste).
- MODERATOR/ADMIN können fehlende Kanäle, Teams oder Turniere direkt im Formular anlegen (z. B. per Dialog), ohne das Formular zu verlassen.
- Gast/USER: Fehlt ein Eintrag, wird ein Hinweis angezeigt, dass er fehlt und das Video daher noch nicht eingereicht werden kann (ohne Kontaktmöglichkeit).
- Felder werden je nach gewählter Kategorie ein- bzw. ausgeblendet (Regeln siehe [datenmodell.md](datenmodell.md)).
- Kein Spamschutz (vorerst).
