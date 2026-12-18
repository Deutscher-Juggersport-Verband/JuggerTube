#!/usr/bin/env bash
# Prüft Produktion und Staging (alle 5 Minuten per Cron) und meldet per Telegram (alert.sh),
# wenn eine Umgebung ausfällt und wenn sie wieder läuft – nicht bei jedem Lauf.
#   healthcheck.sh [production] [staging]
# Geprüft werden die Container db, backend und nginx (Status und Healthcheck) sowie
# <APP_BASE_URL>/api/health über den Proxy (Staging: 401 der Basic Auth gilt als erreichbar).
# Gemeldet wird erst nach FAILS_BEFORE_ALERT Fehlschlägen in Folge, damit ein Deployment
# (Neustart der Container) keinen Alarm auslöst. Zustand: /srv/juggertube/state/health-<env>.
set -uo pipefail

ROOT="${JUGGERTUBE_ROOT:-/srv/juggertube}"
HERE="$(cd "$(dirname "$0")" && pwd)"
FAILS_BEFORE_ALERT="${FAILS_BEFORE_ALERT:-2}"
STATE_DIR="$ROOT/state"
mkdir -p "$STATE_DIR"

problems() {
  local env_name="$1" base="$ROOT/$1" jt="$ROOT/$1/deploy/jt.sh"
  local status service state health url code expected

  status="$("$jt" "$env_name" ps --all --format '{{.Service}} {{.State}} {{.Health}}' 2>&1)" \
    || { echo "docker compose ps fehlgeschlagen: $status"; return; }
  for service in db backend nginx; do
    read -r state health <<<"$(awk -v s="$service" '$1 == s { print $2, $3 }' <<<"$status")"
    if [ -z "${state:-}" ]; then
      echo "Container $service fehlt"
    elif [ "$state" != running ] || [ "${health:-healthy}" != healthy ]; then
      echo "Container $service: $state${health:+ ($health)}"
    fi
  done

  url="$(sed -n 's/^APP_BASE_URL=//p' "$base/.env" | tail -n 1 | tr -d '"'"'"' \r')"
  if [ -n "$url" ]; then
    code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "${url%/}/api/health")"
    expected=200
    [ "$env_name" = staging ] && expected="200|401"
    if ! [[ "$code" =~ ^($expected)$ ]]; then
      echo "${url%/}/api/health: HTTP $code"
    fi
  fi
}

check() {
  local env_name="$1" file="$STATE_DIR/health-$1" previous fails found now
  # Nicht eingerichtete Umgebungen (noch kein Deployment) überspringen
  [ -f "$ROOT/$env_name/.env" ] && [ -f "$ROOT/$env_name/image.env" ] || return 0

  previous="$(cat "$file" 2>/dev/null || echo 0)"
  [[ "$previous" =~ ^[0-9]+$ ]] || previous=0
  found="$(problems "$env_name")"
  now="$(date -u '+%Y-%m-%d %H:%M')"

  if [ -z "$found" ]; then
    echo 0 > "$file"
    if [ "$previous" -ge "$FAILS_BEFORE_ALERT" ]; then
      "$HERE/alert.sh" "$(printf 'Juggertube %s: wieder erreichbar\n%s UTC' "$env_name" "$now")"
    fi
    return 0
  fi

  fails=$((previous + 1))
  echo "$fails" > "$file"
  echo "$now UTC $env_name ($fails. Fehlschlag): $(tr '\n' ';' <<<"$found")"
  if [ "$fails" -eq "$FAILS_BEFORE_ALERT" ]; then
    "$HERE/alert.sh" "$(printf 'Juggertube %s: AUSFALL\n%s UTC\n\n%s' "$env_name" "$now" "$found")"
  fi
}

ENVS=("$@")
[ "${#ENVS[@]}" -gt 0 ] || ENVS=(production staging)
for env_name in "${ENVS[@]}"; do
  check "$env_name"
done
exit 0
