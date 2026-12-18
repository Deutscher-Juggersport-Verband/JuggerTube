# Umsetzungsplan

Status: festgelegt.

Reihenfolge und Abnahmekriterien für den AI-Agent, der Juggertube umsetzt. Inhaltliche Details stehen in den verlinkten Planungsdateien und werden hier nicht wiederholt. Bei Widersprüchen gelten die Planungsdateien.

## Regeln für den Agent

- Vor jedem Meilenstein die verlinkten Abschnitte der Planungsdateien lesen.
- Nichts umsetzen, was nicht in der Planung steht; nichts weglassen, was dort steht. Bei Unklarheiten oder Widersprüchen nachfragen statt annehmen.
- Ein Branch und ein Pull Request pro Meilenstein. Die Nutzerin / der Nutzer prüft und merged selbst.
- Nach Abschluss eines Meilensteins ohne Wartezeit mit dem nächsten weitermachen. Der neue Branch baut auf dem Branch des vorherigen Meilensteins auf, solange dieser noch nicht gemerged ist. Die Pull Requests sind dadurch gestapelt und werden der Reihe nach gemerged.
- Zuerst wird alles lokal (ddev) gebaut. Das erste Deployment (Staging, Produktion) erfolgt erst in Meilenstein 10, wenn alles lokal läuft.

## Definition of Done (für jeden Meilenstein)

- Alle Punkte der Checkliste sind umgesetzt, wie in den Planungsdateien beschrieben.
- Tests sind geschrieben und laufen: Backend (pytest), Frontend (Vitest), End-to-End (Cypress) – jeweils soweit der Meilenstein die Ebene betrifft.
- CI (GitHub Actions) ist grün.
- Alle Oberflächentexte sind auf Deutsch und Englisch vorhanden (ab Meilenstein 4).
- Beispieldaten sind um die neuen Entitäten/Funktionen ergänzt (ab Meilenstein 2).

## Beispieldaten

- Flask-CLI-Befehl, der Beispieldaten anlegt: Teams, Turniere, Kanäle, Videos (alle Kategorien und Status) und je ein Account pro Rolle (USER, MODERATOR, ADMIN, bestätigt).
- Wird lokal und auf Staging genutzt, **nie** auf Produktion.
- Zugangsdaten der Beispiel-Accounts stehen in einer eigenen Beispieldatei im Repo (nicht in `.env.example`; keine echten Passwörter).

## Meilensteine

### 1. Projekt-Setup
Referenz: [architektur.md](architektur.md)
- [ ] GitHub-Repo-Struktur: Backend (Flask) und Frontend (React + TypeScript + Vite)
- [ ] ddev-Konfiguration inkl. MySQL und Mailpit
- [ ] Docker-Compose-Setup (Flask, MySQL, nginx) – lokal lauffähig
- [ ] Konfiguration ausschließlich über Umgebungsvariablen, Beispieldatei mit allen Variablen
- [ ] Leere Flask-App unter `/api`, leere React-App unter `/`
- [ ] Test-Setups: pytest, Vitest, Cypress, je ein Beispieltest
- [ ] GitHub Actions: alle Tests bei jedem Pull Request

### 2. Datenmodell
Referenz: [datenmodell.md](datenmodell.md), [api.md](api.md) (Entität `ApiKey`)
- [ ] SQLAlchemy-Modelle für Tournament, Team, Channel, Video, User, ApiKey inkl. Enums
- [ ] Migrationen (Flask-Migrate)
- [ ] Soft Delete (`is_deleted`), automatische `created_at`/`updated_at`
- [ ] Eindeutigkeitsregeln (Turnier: `name` + `start_date`; bei Tournament/Team/Channel/Video zählen gelöschte Einträge nicht, bei User schon)
- [ ] `ApiKey` ohne `is_deleted`/`updated_at`
- [ ] Validierung nach Kategorie (Pydantic): Pflichtfelder, nicht erlaubte Felder ignorieren, Leeren bei Kategoriewechsel
- [ ] CLI-Befehl: ersten ADMIN anlegen
- [ ] CLI-Befehl: Beispieldaten anlegen

### 3. User-Accounts (Backend)
Referenz: [user-accounts.md](user-accounts.md), [rollen-und-rechte.md](rollen-und-rechte.md)
- [ ] Session-Cookie-Authentifizierung, Rechteprüfung nach Rolle
- [ ] Registrierung mit Username-/Passwortregeln, Bestätigungsmail (24 h), erneut senden
- [ ] Login per `username` oder `email`, Sperre nach 5 Fehlversuchen für 2 h, Fehlermeldungen
- [ ] Passwort zurücksetzen (1 h), einheitliche Meldung
- [ ] Kontodaten ändern, E-Mail-Änderung über `pending_email`, Passwortabfrage
- [ ] Account selbst löschen (Regeln inkl. letzter ADMIN)
- [ ] Profilbild-Upload (Formate, 2 MB, Zuschnitt 256×256)
- [ ] Mailversand per SMTP in der Sprache des Users
- [ ] CLI-Befehl: unbestätigte Accounts nach 5 Tagen endgültig löschen

### 4. Frontend-Grundlage
Referenz: [seiten.md](seiten.md) (Allgemein, Sprache, Seitenübersicht)
- [ ] Layout, Navigationsleiste mit Sprachumschalter und Profilbild/Platzhalter
- [ ] Zweisprachigkeit (de/en) inkl. Enum-Werte, Sprachwahl nach Regeln
- [ ] Routing für alle Seiten, Zugriffsschutz nach Rolle
- [ ] Seiten: Registrierung, Login, Passwort zurücksetzen, Kontoseite (ohne API-Keys)

### 5. Entitäten verwalten und Freigabe
Referenz: [seiten.md](seiten.md), [datenmodell.md](datenmodell.md), [rollen-und-rechte.md](rollen-und-rechte.md)
- [ ] API-Endpunkte zum Anlegen, Bearbeiten, Soft-Löschen aller Entitäten
- [ ] Formulare für Tournament, Team, Channel, Video
- [ ] Video einreichen: Status nach Rolle, Felder je Kategorie, Anlegen fehlender Einträge per Dialog (MODERATOR/ADMIN), Hinweis für Gast/USER
- [ ] Pending-Übersicht mit Freigeben/Ablehnen (`reviewed_by_id`, `reviewed_at`), Paginierung
- [ ] Declined-Übersicht (Aufbau wie Pending-Übersicht), Paginierung
- [ ] Listenseiten für Turniere, Teams, Kanäle (nur MODERATOR/ADMIN) mit Bearbeiten/Löschen, Paginierung
- [ ] Kontoseite: eigene Einreichungen mit Status, Paginierung

### 6. Startseite und Videodetailseite
Referenz: [seiten.md](seiten.md) (Startseite, Videodetailseite)
- [ ] Lese-Endpunkte (nur `APPROVED`, nicht gelöscht für Gast/USER)
- [ ] Suche und Filter (Name, Team, Turnier, Kategorie, Kanal)
- [ ] Sortierung inkl. Standard, Videos ohne Aufnahmedatum am Ende
- [ ] Paginierung (20), Zustand in der URL
- [ ] Videodetailseite: alle Felder, interne Felder nur für MODERATOR/ADMIN, YouTube-Einbettung bzw. Link

### 7. Admin-Seiten
Referenz: [seiten.md](seiten.md), [rollen-und-rechte.md](rollen-und-rechte.md)
- [ ] Nutzerverwaltung: Rollen vergeben inkl. Admin-Regeln, Paginierung
- [ ] Gelöschte Einträge (Turniere, Teams, Kanäle, Videos, Nutzerkonten): anzeigen und wiederherstellen, Paginierung
- [ ] Wiederherstellen mit Eindeutigkeitsprüfung (Tournament, Team, Channel, Video), Ablehnung bei Konflikt

### 8. API-Keys und Massenimport
Referenz: [api.md](api.md)
- [ ] API-Keys erzeugen/widerrufen (Kontoseite), Hash-Speicherung, Bearer-Authentifizierung
- [ ] `auto_approve`: nur ADMIN, in Nutzerverwaltung und auf eigener Kontoseite
- [ ] Massenimport: max. 500 Einträge, Verarbeitungsreihenfolge, Verweise über Merkmale, Duplikate überspringen, Ergebnis pro Eintrag
- [ ] Einzelnes Video per Key von MODERATOR/ADMIN → `APPROVED`
- [ ] Ratenbegrenzung (HTTP 429): 60/min pro Key; 30/min pro IP für schreibende Requests ohne Key und ohne Session; lesende Requests ohne Key und Requests mit Session unbegrenzt
- [ ] OpenAPI-/Swagger-Dokumentation

### 9. Aliase und YouTube-Importer
Referenz: [importer.md](importer.md), [datenmodell.md](datenmodell.md) (Aliase), [api.md](api.md), [seiten.md](seiten.md)
- [ ] `aliases` für Tournament und Team: Modell, Migration, Validierung, Import, Auswahl-Endpunkte (`/options`)
- [ ] Formulare für Turnier und Team um das Feld „Aliase“ ergänzen
- [ ] Ordner `importers/` mit eigenem Docker-Image, Konfiguration über Umgebungsvariablen (in `.env.example`)
- [ ] Endpunkt `GET /api/videos/links` (MODERATOR/ADMIN); Importer überspringen vorhandene Videos vor der Zuordnung
- [ ] Titel auswerten, Normalisierung, Zuordnung von Teams und Turnier über Name/Aliase und Jahr
- [ ] Import über `POST /api/import` (Status `PENDING`, `game_system` = `sets`), Pakete zu höchstens 500 Einträgen, Ratenbegrenzung beachten
- [ ] Skript `youtube_history`: einmaliger Import aller Videos über die YouTube Data API, legt die Kanäle an
- [ ] Skript `youtube_feed`: neue Videos über den RSS-Feed (für Cron)
- [ ] Telegram-Nachricht bei jedem Lauf (auch ohne Fehler) mit vollständiger Fehlerliste, Aufteilung langer Nachrichten, Abbruch ebenfalls melden
- [ ] Tests der Importer in der CI
- [ ] Beispieldaten: Aliase bei einigen Teams und Turnieren

### 10. Deployment und Betrieb
Referenz: [architektur.md](architektur.md), [importer.md](importer.md) (Cron)
- [ ] Hetzner Cloud-Server mit Docker Compose, nginx, Let's Encrypt
- [ ] Staging (eigene Subdomain, eigene DB, HTTP Basic Auth) und Produktion
- [ ] GitHub Actions: Push auf `develop` → Staging, Push auf `main` → Produktion; kein Deployment bei fehlschlagenden Tests
- [ ] Cron-Jobs: unbestätigte Accounts löschen (täglich), Backup (wöchentlich), YouTube-Importer `youtube_feed` (täglich)
- [ ] Backups auf Hetzner Storage Box, Aufbewahrung 2 Monate
- [ ] SMTP-Postfach des Hosters angebunden
- [ ] Ersten ADMIN auf Produktion anlegen (Anleitung)

### 11. Importer-Erweiterung: Einordnung nach Kategorie
Referenz: [importer.md](importer.md) (Einordnung eines Videos, Match-Titel auswerten, Turniere), [datenmodell.md](datenmodell.md) (Validierung nach Kategorie)
- [ ] Kategorie `analysis`: Enum, Migration, Validierung, Frontend (Regeln, Übersetzungen), Beispieldaten
- [ ] Turnier bei OTHER optional (Backend und Frontend)
- [ ] Importer: Einordnung (Analyse, Tutorial, Highlights, Match-Kandidat, other) für alle Kanäle
- [ ] Importer: erweiterte Match-Titel (Endung und Jahr optional, `|` ohne Leerzeichen, ` - ` als Teil-Trenner, Zusätze, Klammer-Präfixe, `und`)
- [ ] Importer: Turnier ohne Jahr über das Upload-Datum; Turnier bei Gesamtvideos und Highlights, wenn eindeutig
- [ ] Telegram-Kopfzeile zählt angelegte Videos nach Kategorie
- [ ] Tests mit den Beispieltiteln aus echten Fehlerlisten
