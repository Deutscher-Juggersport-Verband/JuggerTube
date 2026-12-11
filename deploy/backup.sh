#!/usr/bin/env bash
# Wöchentliches Backup einer Umgebung auf die Hetzner Storage Box (restic, verschlüsselt):
# MySQL-Dump und hochgeladene Profilbilder; Stände älter als 2 Monate werden entfernt.
#   backup.sh production
# Zugang zur Storage Box: /srv/juggertube/backup.env (Vorlage deploy/backup.env.example).
set -euo pipefail

ENV_NAME="${1:-production}"
ROOT="${JUGGERTUBE_ROOT:-/srv/juggertube}"
JT="$ROOT/$ENV_NAME/deploy/jt.sh"
set -a; . "$ROOT/backup.env"; set +a
: "${RESTIC_REPOSITORY:?}" "${RESTIC_PASSWORD_FILE:?}"

WORK="$(mktemp -d "${TMPDIR:-/tmp}/juggertube-backup.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/$ENV_NAME"

# Konsistenter Dump ohne Sperren (InnoDB)
"$JT" "$ENV_NAME" exec -T db sh -c \
  'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysqldump --single-transaction --routines --triggers -uroot "$MYSQL_DATABASE"' \
  > "$WORK/$ENV_NAME/database.sql"
[ -s "$WORK/$ENV_NAME/database.sql" ] || { echo "Datenbank-Dump ist leer" >&2; exit 1; }

"$JT" "$ENV_NAME" exec -T backend tar -C /uploads -cf - . > "$WORK/$ENV_NAME/uploads.tar"

restic backup --quiet --host juggertube --tag "$ENV_NAME" "$WORK/$ENV_NAME"
restic forget --quiet --host juggertube --tag "$ENV_NAME" --keep-within 2m --prune
echo "$(date -u +%FT%TZ) Backup $ENV_NAME fertig"
