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

Tests in ddev (pytest nutzt die eigene Datenbank `juggertube_test`, die ddev beim Start anlegt):

```bash
ddev exec -s backend pytest
ddev exec -s frontend npm test
```

Cypress läuft auf dem Host gegen die laufende App. Die Tests brauchen die Beispieldaten (`flask seed`) und lesen Mails aus Mailpit:

```bash
cd frontend && npm ci && CYPRESS_BASE_URL=https://juggertube.ddev.site CYPRESS_MAILPIT_URL=http://juggertube.ddev.site:8025 npx cypress run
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

## CI

GitHub Actions ([.github/workflows/ci.yml](.github/workflows/ci.yml)) führt bei jedem Pull Request pytest (gegen MySQL 8.4), Vitest (inkl. TypeScript-Build) und Cypress (gegen den Docker-Compose-Stack) aus.
