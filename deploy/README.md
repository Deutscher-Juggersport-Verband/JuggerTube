# Deployment und Betrieb

Produktion und Staging laufen auf einem Hetzner-Cloud-Server mit Docker Compose (siehe [architektur.md](../docs/planning/architektur.md)).

```text
Internet ──► Proxy (nginx + certbot, Port 80/443, Let's Encrypt)
              ├─ PROD_DOMAIN    ──► juggertube-production: nginx (Frontend) ─► backend ─► MySQL
              └─ STAGING_DOMAIN ──► juggertube-staging:    nginx (Frontend) ─► backend ─► MySQL
                 (HTTP Basic Auth)
```

- **Images:** GitHub Actions baut Backend, nginx (mit Frontend) und Importer erst nach bestandenen Tests und legt sie in die GitHub Container Registry (GHCR). Dann verbindet sich der Workflow per SSH und startet die Umgebung mit genau diesen Images.
  - Push auf `develop` geht nach Staging, Push auf `main` nach Produktion ([deploy.yml](../.github/workflows/deploy.yml)).
- **Jede Umgebung** hat eigene Datenbank, eigene Profilbilder, eigene `.env` und ein eigenes Compose-Projekt.
- **Migrationen** laufen beim Start des Backends. Staging erhält bei jedem Deployment die Beispieldaten; Produktion nie.

| Datei | Zweck |
|---|---|
| [setup-server.sh](setup-server.sh) | einmalige Einrichtung des Servers |
| [compose.yml](compose.yml), [jt.sh](jt.sh) | eine Umgebung; `jt.sh <production\|staging> …` ruft Docker Compose damit auf |
| [deploy.sh](deploy.sh) | Deployment, aufgerufen von GitHub Actions |
| [proxy/](proxy/) | gemeinsamer Proxy mit HTTPS und Basic Auth |
| [backup.sh](backup.sh) | wöchentliches Backup mit restic auf die Storage Box |
| [crontab](crontab) | Cron-Jobs |
| [alert.sh](alert.sh), [cron-job.sh](cron-job.sh), [healthcheck.sh](healthcheck.sh) | Meldungen bei Serverfehlern per Telegram (Abschnitt 9) |
| [env.server.example](env.server.example), [backup.env.example](backup.env.example), [alert.env.example](alert.env.example), [proxy/env.example](proxy/env.example) | Vorlagen für die Werte auf dem Server |

Auf dem Server liegt alles unter `/srv/juggertube`:

```text
/srv/juggertube/
  proxy/                       .env, staging.htpasswd, compose.yml, templates/
  production/  .env  image.env  deploy/   (deploy/ aktualisiert GitHub Actions)
  staging/     .env  image.env  deploy/
  backup.env   restic-password   alert.env
  logs/        cron.log  importer.log  backup.log  health.log
  state/       health-production  health-staging   (Zähler des Healthchecks)
```

## 1. Vorbereitung (Konten und Zugänge)

Diese Schritte kann nur die verantwortliche Person erledigen:

1. **Hetzner-Cloud-Server** mit Ubuntu 24.04 anlegen (z. B. CX22). Beim Anlegen den eigenen SSH-Schlüssel für `root` hinterlegen.
2. **DNS:** A-Einträge (und AAAA, falls IPv6 genutzt wird) für die Produktions-Domain und die Staging-Subdomain auf den Server setzen.
3. **Hetzner Storage Box** für die Backups bestellen und SSH-Zugang aktivieren.
4. **SMTP-Zugangsdaten** des Postfachs beim Hoster bereithalten.
5. **GitHub:** Environments `staging` und `production` anlegen (Schritt 5).
6. **Für den YouTube-Importer:**
   - Telegram-Bot anlegen (@BotFather): Token und Chat-ID bereithalten.
   - Key für die YouTube Data API v3 erzeugen (Google Cloud Console).
7. **Für Meldungen bei Serverfehlern:** einen zweiten Telegram-Bot anlegen (@BotFather), getrennt vom Bot des Importers: Token und Chat-ID bereithalten (Abschnitt 9).

## 2. Server einrichten

Den Deploy-Schlüssel für GitHub Actions auf dem eigenen Rechner erzeugen:

```bash
ssh-keygen -t ed25519 -N "" -C "github-actions-juggertube" -f juggertube-deploy
```

Das Repository auf den Server kopieren (nur für die Einrichtung) und das Skript als root ausführen:

```bash
scp -r deploy root@SERVER:/root/juggertube-deploy
ssh root@SERVER 'bash /root/juggertube-deploy/setup-server.sh "$(cat)"' < juggertube-deploy.pub
```

Das Skript erledigt Folgendes:
- installiert Docker, restic und automatische Sicherheitsupdates;
- legt den Nutzer `deploy` an (Docker-Rechte, Deploy-Schlüssel);
- erlaubt SSH nur mit Schlüssel und öffnet in der Firewall nur 22, 80 und 443;
- legt `/srv/juggertube` an und installiert die Cron-Jobs.

Alle weiteren Befehle laufen als `deploy` (`ssh deploy@SERVER`), sofern nicht anders angegeben.

## 3. Proxy und HTTPS

```bash
cd /srv/juggertube/proxy
cp env.example .env && nano .env      # PROD_DOMAIN, STAGING_DOMAIN, LETSENCRYPT_EMAIL
docker run --rm -it httpd:2.4-alpine htpasswd -nB staging > staging.htpasswd   # Passwort für Staging
./issue-certs.sh                     # Zertifikate für beide Domains (DNS muss schon zeigen)
docker compose up -d
```

- `issue-certs.sh` stimmt mit `--agree-tos` den Bedingungen von Let's Encrypt zu.
- Danach erneuert der certbot-Container die Zertifikate selbst; nginx lädt sie alle 6 Stunden neu.
- Weitere Staging-Zugänge: `htpasswd -nB <name>` erneut ausführen und die Zeile an `staging.htpasswd` anhängen.
- Änderungen an `deploy/proxy` im Repository werden nicht automatisch übernommen. Dazu die Dateien nach `/srv/juggertube/proxy` kopieren (ohne `.env` und `staging.htpasswd`) und `docker compose up -d` ausführen.

## 4. Werte der Umgebungen

Für jede Umgebung eine eigene `.env` mit eigenen Passwörtern anlegen:

```bash
cp /srv/juggertube/production/deploy/env.server.example /srv/juggertube/production/.env
cp /srv/juggertube/staging/deploy/env.server.example /srv/juggertube/staging/.env
chmod 600 /srv/juggertube/*/.env
```

- `SECRET_KEY` und Passwörter erzeugen, z. B. mit `openssl rand -hex 32`.
- `APP_BASE_URL` = `https://<Domain der Umgebung>`.
- SMTP-Werte eintragen.
- Die Importer-Werte (`JT_API_KEY`, `YOUTUBE_API_KEY`, `TELEGRAM_*`) nur in Produktion; `JT_API_KEY` erst nach Schritt 6.

## 5. GitHub

1. **Environments** `staging` und `production` anlegen (Settings → Environments). Für `production` kann eine Freigabe durch eine Person verlangt werden („Required reviewers“).
2. **Secrets** in beiden Environments:

| Secret | Wert |
|---|---|
| `SSH_HOST` | IP-Adresse oder Name des Servers |
| `SSH_USER` | `deploy` |
| `SSH_PRIVATE_KEY` | Inhalt von `juggertube-deploy` (privater Schlüssel aus Schritt 2) |
| `SSH_KNOWN_HOSTS` | Ausgabe von `ssh-keyscan SERVER` |

3. **Erstes Deployment:** Push auf `develop` für Staging, auf `main` für Produktion, oder den letzten Lauf von „Deploy“ unter Actions erneut starten. Die Images landen als Pakete `backend`, `nginx` und `importer` im GitHub-Konto. Der Workflow meldet sich beim Deployment mit seinem kurzlebigen Token an; auf dem Server wird kein GitHub-Token gespeichert.

## 6. Ersten ADMIN auf Produktion anlegen

Nach dem ersten Deployment auf Produktion:

```bash
/srv/juggertube/production/deploy/jt.sh production exec backend flask --app wsgi create-admin --language de
```

- Der Befehl fragt Benutzername, E-Mail und Passwort ab; der Account ist direkt bestätigt.
- Danach unter `https://<PROD_DOMAIN>/login` anmelden.
- Weitere ADMINs und MODERATORen vergibt dieser ADMIN in der Nutzerverwaltung.
- Auf Staging gibt es die Beispiel-Accounts aus `backend/seed/accounts.example.json`.

## 7. Backup (Storage Box, restic)

Einmalig als `deploy` einrichten:

```bash
ssh-keygen -t ed25519 -N "" -f ~/.ssh/storagebox
# Öffentlichen Schlüssel bei der Storage Box hinterlegen (Hetzner-Doku „Storage Box: SSH-Keys“), z. B.:
cat ~/.ssh/storagebox.pub | ssh -p 23 uXXXXX@uXXXXX.your-storagebox.de install-ssh-key
cat >> ~/.ssh/config <<'CONF'
Host storagebox
  HostName uXXXXX.your-storagebox.de
  User uXXXXX
  Port 23
  IdentityFile ~/.ssh/storagebox
CONF
ssh storagebox ls   # Host-Schlüssel bestätigen

cp /srv/juggertube/production/deploy/backup.env.example /srv/juggertube/backup.env
openssl rand -hex 32 > /srv/juggertube/restic-password && chmod 600 /srv/juggertube/restic-password
set -a; . /srv/juggertube/backup.env; set +a; restic init
/srv/juggertube/production/deploy/backup.sh production   # erster Lauf zum Testen
```

- **Das restic-Passwort zusätzlich außerhalb des Servers aufbewahren.** Ohne es ist das Backup nicht lesbar.
- Jeden Sonntag sichert das Backup die Produktion: Datenbank-Dump und Profilbilder. Stände älter als 2 Monate werden gelöscht.
- Staging wird nicht gesichert, da es nur Beispieldaten enthält.

**Wiederherstellen:**

```bash
set -a; . /srv/juggertube/backup.env; set +a
restic snapshots --tag production
restic restore latest --tag production --target /tmp/restore
JT=/srv/juggertube/production/deploy/jt.sh
$JT production exec -T db sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -uroot "$MYSQL_DATABASE"' < /tmp/restore/tmp/*/production/database.sql
$JT production exec -T backend tar -C /uploads -xf - < /tmp/restore/tmp/*/production/uploads.tar
rm -rf /tmp/restore
```

## 8. YouTube-Importer

1. Als ADMIN auf Produktion einen API-Key auf der Kontoseite erzeugen, **ohne** `auto_approve`. Den Key als `JT_API_KEY` in `/srv/juggertube/production/.env` eintragen, dazu `YOUTUBE_API_KEY`, `TELEGRAM_BOT_TOKEN` und `TELEGRAM_CHAT_ID`.
2. Teams und Turniere (mit Aliasen) pflegen. Videos werden nur zugeordnet, wenn beide Teams und das Turnier existieren.
3. Für jeden neuen Kanal einmalig alle bisherigen Videos importieren; das legt auch den Kanal an (`--channel` ist mehrfach möglich):

   ```bash
   /srv/juggertube/production/deploy/jt.sh production run --rm importer python -m importers.youtube_history --channel <Kanal-ID>
   ```

4. Beim Kanal unter Verwaltung → Kanäle „Täglich importieren“ einschalten. Danach holt `youtube_feed` täglich per Cron neue Videos aller eingeschalteten Kanäle. Die Fehlerliste kommt nach jedem Lauf per Telegram.

Bis Dezember 2026 standen die Kanäle in `YOUTUBE_CHANNEL_IDS`. Die Variable wird nicht mehr gelesen und kann aus der `.env` entfernt werden; die Migration `d7a3c91e5b20` schaltet den täglichen Import für die drei bisherigen Kanäle ein.

## 9. Meldungen bei Serverfehlern (Telegram)

Ein eigener Telegram-Bot (nicht der des Importers) meldet:

| Was | Wer meldet | Wann |
|---|---|---|
| HTTP-500-Fehler im Backend | Backend ([alerts.py](../backend/app/alerts.py)) | sofort; gleicher Fehler höchstens alle 10 Minuten (`ALERT_MIN_INTERVAL_SECONDS`), unterdrückte werden mitgezählt |
| gescheiterter Cron-Job (Exit-Code ≠ 0) | [cron-job.sh](cron-job.sh) | nach dem Lauf, mit den letzten 20 Zeilen der Ausgabe |
| Produktion oder Staging nicht erreichbar | [healthcheck.sh](healthcheck.sh), alle 5 Minuten | nach 2 Fehlschlägen in Folge (Deployments lösen keinen Alarm aus) und wenn die Umgebung wieder läuft |

Der Healthcheck prüft die Container `db`, `backend` und `nginx` (laufend und healthy) und `<APP_BASE_URL>/api/health` über den Proxy; bei Staging gilt die Antwort 401 der Basic Auth als erreichbar.

Einrichtung:

```bash
cp /srv/juggertube/production/deploy/alert.env.example /srv/juggertube/alert.env
chmod 600 /srv/juggertube/alert.env
nano /srv/juggertube/alert.env                                   # Token und Chat-ID
mkdir -p /srv/juggertube/state
crontab /srv/juggertube/production/deploy/crontab                # neue Cron-Jobs übernehmen
/srv/juggertube/production/deploy/alert.sh "Test: Juggertube-Alarm"   # Testnachricht
```

Das Backend liest die Werte beim Start (`jt.sh` übergibt `alert.env` an Docker Compose). Nach dem Anlegen oder Ändern von `alert.env` die Backends neu erstellen: `jt.sh production up -d backend` und `jt.sh staging up -d backend`. Ohne `alert.env` laufen alle Skripte weiter, es gehen nur keine Meldungen raus.

## Cron-Jobs (Zeiten in UTC)

| Job | Zeit | Umgebung |
|---|---|---|
| Unbestätigte Accounts löschen (`delete-unverified-accounts`) | täglich 03:15 / 03:20 | Produktion / Staging |
| YouTube-Importer `youtube_feed` | täglich 17:17 | Produktion |
| Backup | sonntags 02:30 | Produktion |
| Healthcheck | alle 5 Minuten | Produktion und Staging |

Alle Jobs außer dem Healthcheck laufen über `cron-job.sh` und werden bei einem Fehlschlag per Telegram gemeldet. Ausgaben stehen in `/srv/juggertube/logs/`; die Logs werden wöchentlich rotiert. Geänderte Cron-Jobs übernehmen: `crontab /srv/juggertube/production/deploy/crontab`.

## Nützliche Befehle

```bash
JT=/srv/juggertube/production/deploy/jt.sh
$JT production ps
$JT production logs -f --tail 100 backend
$JT production exec backend flask --app wsgi --help
cat /srv/juggertube/production/image.env        # laufende Version (Commit)
```

**Zurück auf eine frühere Version:** in GitHub den Lauf „Deploy“ des gewünschten Commits erneut starten.
