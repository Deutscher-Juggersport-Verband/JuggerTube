#!/usr/bin/env bash
# Docker Compose für eine Umgebung auf dem Server, z. B.:
#   jt.sh production ps
#   jt.sh production exec backend flask --app wsgi create-admin
#   jt.sh staging logs -f backend
set -euo pipefail

ENV_NAME="${1:-}"
case "$ENV_NAME" in
  production | staging) ;;
  *) echo "Aufruf: $0 <production|staging> <docker-compose-Argumente>" >&2; exit 2 ;;
esac
shift

ROOT="${JUGGERTUBE_ROOT:-/srv/juggertube}"
BASE="$ROOT/$ENV_NAME"
[ -f "$BASE/.env" ] || { echo "Fehlt: $BASE/.env (Vorlage: deploy/env.server.example)" >&2; exit 2; }
[ -f "$BASE/image.env" ] || { echo "Fehlt: $BASE/image.env (wird beim ersten Deployment geschrieben)" >&2; exit 2; }

# Telegram-Bot für Serverfehler, gemeinsam für beide Umgebungen (alert.env.example)
ALERT_ENV=()
[ -f "$ROOT/alert.env" ] && ALERT_ENV=(--env-file "$ROOT/alert.env")

export DEPLOY_ENV="$ENV_NAME"
exec docker compose \
  --project-directory "$BASE" \
  -f "$BASE/deploy/compose.yml" \
  "${ALERT_ENV[@]}" \
  --env-file "$BASE/.env" \
  --env-file "$BASE/image.env" \
  "$@"
