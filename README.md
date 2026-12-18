# Juggertube

Webapp zur Verwaltung und Darstellung von Juggervideos. Planung: [docs/planning](docs/planning/README.md).

## Aufbau

| Ordner | Inhalt |
|---|---|
| `backend/` | Flask-API unter `/api` (Python 3.12, pytest) |
| `frontend/` | React + TypeScript + Vite, Bootstrap/SCSS (Node 22, Vitest, Cypress) |
| `nginx/` | nginx für Docker Compose: Frontend ausliefern, `/api` an Flask |
| `.ddev/` | lokale Entwicklung mit ddev (MySQL 8.4, Mailpit) |
| `docker-compose.yml` | produktionsnahes Setup: Flask, MySQL, nginx |

Konfiguration läuft ausschließlich über Umgebungsvariablen. Vorlage mit allen Variablen: [.env.example](.env.example).

## Lokale Entwicklung (ddev)

```bash
ddev start
```

- App: https://juggertube.ddev.site (Frontend mit Hot Reload, `/api` → Flask mit Auto-Reload)
- Mailpit: `ddev mailpit` (fängt alle Mails ab, z. B. Bestätigungs- und Reset-Mails)
- Datenbank: `ddev mysql`

Datenbank und CLI-Befehle (Migrationen laufen beim Start des Backends automatisch):

```bash
ddev exec -s backend flask --app wsgi seed           # Beispieldaten (nur lokal/Staging)
ddev exec -s backend flask --app wsgi create-admin   # ersten ADMIN anlegen
ddev exec -s backend flask --app wsgi delete-unverified-accounts   # unbestätigte Accounts > 5 Tage löschen
ddev exec -s backend flask --app wsgi db migrate -m "Beschreibung"   # neue Migration
```

Zugangsdaten der Beispiel-Accounts: [backend/seed/accounts.example.json](backend/seed/accounts.example.json).
Dort stehen auch Beispiel-API-Keys für Moderator und Admin (nur lokal/Staging; der Key des Admins gibt Importe direkt frei).

Einmaliger Import der Excel-Liste aller Juggervideos (Blätter `DATA-Channels`, `DATA-Teams`, `Output-Tournaments`, `DATA-Videos`; Regeln in [backend/app/excel_import.py](backend/app/excel_import.py)). Die Datei muss im Container liegen, z. B. in `backend/`. Bereits vorhandene Einträge werden übersprungen, fehlerhafte Zeilen mit Blatt, Zeile und Grund ausgegeben:

```bash
ddev exec -s backend flask --app wsgi import-excel liste.xlsx --dry-run              # nur prüfen
ddev exec -s backend flask --app wsgi import-excel liste.xlsx --report fehler.json   # importieren, Fehlerliste als JSON
```

## API

- Dokumentation (Swagger): `/api/docs/swagger/`, Spezifikation unter `/api/docs/openapi.json`.
- API-Keys erzeugen MODERATOR und ADMIN auf der Kontoseite; Übergabe per `Authorization: Bearer <key>`.
- Ratenbegrenzung: 60 Requests/Minute pro Key; ohne Key und ohne Session 30 schreibende Requests/Minute pro IP (HTTP 429). Abschalten nur für End-to-End-Tests (`RATE_LIMIT_ENABLED=false`, gesetzt in `docker-compose.test.yml`).

Massenimport mit dem Beispiel-Key (Format siehe [docs/planning/api.md](docs/planning/api.md)):

```bash
curl -X POST https://juggertube.ddev.site/api/import \
  -H "Authorization: Bearer jt_beispiel-moderator-api-key" -H "Content-Type: application/json" \
  -d '{"teams": [{"name": "Neues Team", "city": "Kiel"}]}'
```

Tests in ddev (pytest nutzt die eigene Datenbank `juggertube_test`, die ddev beim Start anlegt):

```bash
ddev exec -s backend pytest
ddev exec -s frontend npm test
```

Cypress läuft auf dem Host gegen die laufende App. Die Tests brauchen die Beispieldaten (`flask seed`) und lesen Mails aus Mailpit. In ddev ist die Ratenbegrenzung aktiv; da sich Cypress oft hintereinander anmeldet, kann ein vollständiger Lauf dort an das Limit von 30 Anmeldungen pro Minute stoßen. Dann den Docker-Compose-Teststack nutzen (siehe unten), der sie abschaltet:

```bash
cd frontend && npm ci && CYPRESS_BASE_URL=https://juggertube.ddev.site CYPRESS_MAILPIT_URL=http://juggertube.ddev.site:8025 npx cypress run
```

## YouTube-Importer

Eigener Ordner [importers/](importers/) mit eigenem Docker-Image. Die Skripte importieren Videos von YouTube-Kanälen, bestimmen die Kategorie aus dem Videotitel (Match, Analyse, Pompfenbau, Training, Highlights, Sonstiges), ordnen bei Matches Teams und Turnier über den Titel zu (Name oder Aliase, Turnier über das Jahr oder das Upload-Datum) und schicken nach jedem Lauf die Fehlerliste an Telegram. Regeln: [docs/planning/importer.md](docs/planning/importer.md).

- `youtube_history --channel <Kanal-ID>`: alle bisherigen Videos eines Kanals über die YouTube Data API; legt den Kanal an. `--channel` ist mehrfach möglich; ohne `--channel` gilt die Liste der Kanäle mit täglichem Import.
- `youtube_feed`: neue Videos aus den RSS-Feeds aller Kanäle, bei denen „täglich importieren“ eingeschaltet ist (Kanal bearbeiten unter Verwaltung → Kanäle; nur bei Links der Form `https://www.youtube.com/channel/<Kanal-ID>`). Für den täglichen Cron-Job.

Zugriff nur über die API (`JT_API_URL`) mit dem Key einer MODERATOR-/ADMIN-Person **ohne** `auto_approve` (`JT_API_KEY`); importierte Videos landen in der Pending-Übersicht. Alle Variablen stehen in [.env.example](.env.example).

```bash
docker compose run --rm importer python -m importers.youtube_feed
docker compose run --rm importer python -m importers.youtube_history --channel UC1EXd2J8aqwiKC64yvIMKGQ
```

Lokal gegen ddev, z. B. mit dem Beispiel-Key des Moderators (Telegram-Bot und Chat sind Pflicht):

```bash
docker build -t juggertube-importer importers
docker run --rm --network ddev-juggertube_default -e JT_API_URL=http://backend:5000/api -e JT_API_KEY=jt_beispiel-moderator-api-key -e TELEGRAM_BOT_TOKEN=… -e TELEGRAM_CHAT_ID=… juggertube-importer python -m importers.youtube_feed
```

Tests (Python 3.12):

```bash
cd importers && pip install -r requirements-dev.txt && pytest
```

## Docker Compose (produktionsnah)

```bash
cp .env.example .env   # Werte anpassen
docker compose up -d --build
```

App unter http://localhost:8080 (Port per `HTTP_PORT`). Das Backend wendet beim Start die Migrationen an.

Für Tests (wie in der CI) zusätzlich mit Mailpit:

```bash
docker compose -f docker-compose.yml -f docker-compose.test.yml up -d --build --wait
docker compose exec backend flask --app wsgi seed
```

Läuft ddev parallel, ist Port 8025 belegt: dann `MAILPIT_PORT=8027` setzen und Cypress mit `CYPRESS_MAILPIT_URL=http://localhost:8027` starten.

## Deployment

Produktion und Staging laufen auf einem Hetzner-Cloud-Server: Push auf `develop` deployt nach Staging, Push auf `main` nach Produktion, jeweils nur nach bestandenen Tests ([.github/workflows/deploy.yml](.github/workflows/deploy.yml)). Einrichtung, Proxy/HTTPS, ersten ADMIN anlegen, Backups und Cron-Jobs: [deploy/README.md](deploy/README.md).

## CI

GitHub Actions ([.github/workflows/ci.yml](.github/workflows/ci.yml)) führt bei jedem Pull Request pytest (gegen MySQL 8.4), die Importer-Tests (pytest, inkl. Bau des Importer-Images), Vitest (inkl. TypeScript-Build) und Cypress (gegen den Docker-Compose-Stack) aus.
