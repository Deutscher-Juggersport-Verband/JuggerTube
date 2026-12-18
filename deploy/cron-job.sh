#!/usr/bin/env bash
# Führt einen Cron-Job aus und meldet per Telegram (alert.sh), wenn er mit Exit-Code ≠ 0 endet:
#   cron-job.sh "<Name>" <Befehl> [Argumente …]
# Die Ausgabe des Befehls geht unverändert nach stdout (in crontab ins Log umgeleitet);
# die letzten Zeilen stehen zusätzlich in der Meldung. Exit-Code wie der Befehl.
set -uo pipefail

NAME="${1:?Name fehlt}"
shift
[ "$#" -gt 0 ] || { echo "Aufruf: $0 <Name> <Befehl …>" >&2; exit 2; }
HERE="$(cd "$(dirname "$0")" && pwd)"

OUTPUT="$(mktemp "${TMPDIR:-/tmp}/juggertube-cron.XXXXXX")"
trap 'rm -f "$OUTPUT"' EXIT

echo "$(date -u +%FT%TZ) Start: $NAME"
"$@" 2>&1 | tee "$OUTPUT"
CODE="${PIPESTATUS[0]}"

if [ "$CODE" -ne 0 ]; then
  echo "$(date -u +%FT%TZ) Fehlgeschlagen (Exit $CODE): $NAME"
  "$HERE/alert.sh" "$(printf 'Juggertube: Cron-Job fehlgeschlagen\n%s\nExit-Code %s, %s UTC\n\nLetzte Ausgabe:\n%s' \
    "$NAME" "$CODE" "$(date -u '+%Y-%m-%d %H:%M')" "$(tail -n 20 "$OUTPUT")")"
fi
exit "$CODE"
