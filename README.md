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
- Mailpit: `ddev mailpit`
- Datenbank: `ddev mysql`

Tests in ddev:

```bash
ddev exec -s backend pytest
ddev exec -s frontend npm test
```

Cypress läuft auf dem Host gegen die laufende App:

```bash
cd frontend && npm ci && CYPRESS_BASE_URL=https://juggertube.ddev.site npx cypress run
```

## Docker Compose (produktionsnah)

```bash
cp .env.example .env   # Werte anpassen
docker compose up -d --build
```

App unter http://localhost:8080 (Port per `HTTP_PORT`).

## CI

GitHub Actions ([.github/workflows/ci.yml](.github/workflows/ci.yml)) führt bei jedem Pull Request pytest, Vitest (inkl. TypeScript-Build) und Cypress (gegen den Docker-Compose-Stack) aus.
