#!/usr/bin/env bash
# Nachricht an den Telegram-Bot für Serverfehler (nicht der Bot des Importers):
#   alert.sh "Text"
# Zugang: /srv/juggertube/alert.env (Vorlage deploy/alert.env.example). Fehlt er, wird die
# Nachricht nur ausgegeben; das Skript endet trotzdem mit 0, damit Aufrufer weiterlaufen.
set -uo pipefail

TEXT="${1:?Text fehlt}"
ROOT="${JUGGERTUBE_ROOT:-/srv/juggertube}"
if [ -f "$ROOT/alert.env" ]; then
  set -a; . "$ROOT/alert.env"; set +a
fi

echo "$TEXT"
if [ -z "${ALERT_TELEGRAM_BOT_TOKEN:-}" ] || [ -z "${ALERT_TELEGRAM_CHAT_ID:-}" ]; then
  echo "Telegram-Alarm nicht konfiguriert ($ROOT/alert.env)" >&2
  exit 0
fi

# Telegram erlaubt 4096 Zeichen pro Nachricht
if [ "${#TEXT}" -gt 3500 ]; then
  TEXT="${TEXT:0:3499}…"
fi

if ! curl -fsS --max-time 15 -o /dev/null \
  "${TELEGRAM_API:-https://api.telegram.org}/bot${ALERT_TELEGRAM_BOT_TOKEN}/sendMessage" \
  --data-urlencode "chat_id=${ALERT_TELEGRAM_CHAT_ID}" \
  --data-urlencode "text=${TEXT}" \
  --data-urlencode "disable_web_page_preview=true"; then
  echo "Telegram-Alarm fehlgeschlagen" >&2
fi
exit 0
