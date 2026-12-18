# Architektur

Status: festgelegt.

## Tech-Stack

| Bereich | Technologie |
|---|---|
| Datenbank | MySQL |
| Backend | Python, Flask (REST-API, Session-Cookie-Auth) |
| ORM | SQLAlchemy |
| Migrationen | Flask-Migrate (Alembic) |
| Validierung | Pydantic |
| API-Dokumentation | OpenAPI/Swagger, automatisch aus den Pydantic-Modellen erzeugt mit SpecTree (Dekoratoren an den bestehenden Flask-Routen, ohne eigene Validierung); Swagger-UI unter `/api/docs/swagger/` |
| Frontend | React mit TypeScript, Vite, Bootstrap, SCSS |
| Lokale Entwicklung | ddev (inkl. Mailpit für Mails) |
| Produktion | Hetzner Cloud-Server, Docker Compose |
| Webserver / Reverse-Proxy | nginx mit Let's Encrypt (HTTPS) |
| Code-Hosting | GitHub |
| CI/CD | GitHub Actions |

## Aufbau

- Frontend und Backend laufen unter derselben Domain: Backend unter `/api`, Frontend unter allen übrigen Pfaden. Dadurch kein CORS nötig, Session-Cookie gilt für beide.
- Profilbilder werden im Dateisystem des Servers gespeichert (Pfad per Umgebungsvariable).
- Konfiguration (DB-Zugang, SMTP, Secret Key, Upload-Pfad) ausschließlich über Umgebungsvariablen.

## Server (Hetzner Cloud)

- Betrieb mit Docker Compose; Container: Flask-Backend, MySQL, nginx (liefert das gebaute Frontend aus, leitet `/api` an Flask weiter, HTTPS per Let's Encrypt).
- Produktion und Staging laufen auf demselben Server, getrennt durch eigene Subdomain und eigene Datenbank.
- Staging ist durch ein Passwort geschützt (HTTP Basic Auth in nginx).

## Hintergrund-Jobs

| Job | Intervall | Zweck |
|---|---|---|
| Unbestätigte Accounts löschen | täglich | Accounts ohne `email_verified_at`, älter als 5 Tage, endgültig löschen |
| Backup | wöchentlich | siehe Backups |
| YouTube-Importer (`youtube_feed`) | täglich | neue Match-Videos importieren, siehe [importer.md](importer.md) |

Ausführung: Flask-CLI-Befehl, per Cron auf dem Server aufgerufen. Lokal manuell ausführbar. Ausnahme: Der YouTube-Importer läuft als eigener Container (`importers/`) und greift nur über die API zu.

## Backups

- Inhalt: MySQL-Datenbank (Dump) und hochgeladene Profilbilder.
- Intervall: 1× pro Woche.
- Aufbewahrung: 2 Monate, ältere Backups werden automatisch gelöscht.
- Speicherort: Hetzner Storage Box (getrennt vom App-Server).
- Ausführung per Cron.

## Tests

| Ebene | Werkzeug |
|---|---|
| Backend (Unit + Integration gegen Test-DB) | pytest |
| Frontend (Komponenten) | Vitest + React Testing Library |
| End-to-End | Cypress |

## CI/CD (GitHub Actions)

- Tests (Backend, Frontend, End-to-End) laufen bei jedem Pull Request.
- Push auf `develop` → automatisches Deployment auf Staging.
- Push auf `main` → automatisches Deployment auf Produktion.
- Tests laufen vor jedem Deployment; schlagen sie fehl, wird nicht deployt.

## Festlegungen bei der Umsetzung (Meilenstein 10)

Dateien und Anleitung: [deploy/](../../deploy/README.md).

- **Deployment:**
  - GitHub Actions baut nach bestandenen Tests die Images (Backend, nginx mit Frontend, Importer) und legt sie in die GitHub Container Registry.
  - Danach startet der Workflow per SSH die Umgebung mit genau diesen Images (Tag = Commit).
  - Auf dem Server wird nichts gebaut und kein GitHub-Token gespeichert.
- **Proxy:**
  - Ein gemeinsamer Proxy-Stack (nginx + certbot) nimmt Port 80/443 an, stellt die Let's-Encrypt-Zertifikate aus und erneuert sie.
  - Er leitet je Subdomain an das nginx der Umgebung weiter; die HTTP Basic Auth für Staging sitzt hier.
  - Jede Umgebung ist ein eigenes Compose-Projekt mit eigener Datenbank und eigenen Profilbildern.
- **Backend auf dem Server:**
  - gunicorn mit einem Prozess und mehreren Threads, weil die Zähler der Ratenbegrenzung im Speicher des Prozesses liegen.
  - `PROXY_COUNT=2` (Proxy + nginx der Umgebung).
- **Staging:** Die Beispieldaten werden bei jedem Deployment angelegt (bestehende bleiben unverändert).
- **Backups:**
  - restic (verschlüsselt) über SFTP auf die Storage Box; `restic forget --keep-within 2m --prune`.
  - Gesichert wird nur die Produktion, weil Staging nur Beispieldaten enthält.
- **Cron-Jobs:** im Crontab des Nutzers `deploy` auf dem Server.
  - Unbestätigte Accounts löschen: beide Umgebungen.
  - `youtube_feed` und Backup: nur Produktion.
  - Healthcheck beider Umgebungen alle 5 Minuten.
- **Meldungen bei Serverfehlern:** eigener Telegram-Bot (getrennt vom Bot des Importers), Zugang in `/srv/juggertube/alert.env`. Gemeldet werden HTTP-500-Fehler des Backends (gleicher Fehler höchstens alle 10 Minuten), gescheiterte Cron-Jobs (Exit-Code ≠ 0) sowie Ausfall und Wiederkehr einer Umgebung (nach 2 Fehlschlägen des Healthchecks in Folge). Details: [deploy/README.md](../../deploy/README.md).
- **Server-Einrichtung:** Skript [setup-server.sh](../../deploy/setup-server.sh) plus Anleitung. Es richtet Docker, den Nutzer `deploy`, die Firewall (22/80/443), SSH nur mit Schlüssel, restic und die Cron-Jobs ein.
