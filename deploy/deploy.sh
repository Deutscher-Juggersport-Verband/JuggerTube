#!/usr/bin/env bash
# Deployment einer Umgebung; aufgerufen von GitHub Actions per SSH:
#   deploy.sh <production|staging> <image-prefix> <image-tag>   (GHCR-Token über stdin)
# Holt die getesteten Images, startet die Umgebung neu (Migrationen laufen beim Start des
# Backends) und legt auf Staging die Beispieldaten an (nie auf Produktion).
set -euo pipefail

ENV_NAME="${1:?Umgebung fehlt}"
IMAGE_PREFIX="${2:?Image-Präfix fehlt}"
IMAGE_TAG="${3:?Image-Tag fehlt}"
case "$ENV_NAME" in production | staging) ;; *) echo "Unbekannte Umgebung: $ENV_NAME" >&2; exit 2 ;; esac

BASE="${JUGGERTUBE_ROOT:-/srv/juggertube}/$ENV_NAME"
JT="$BASE/deploy/jt.sh"

# Anmeldung bei GHCR nur für dieses Deployment (kurzlebiger Token aus dem Workflow)
if [ ! -t 0 ]; then
  TOKEN="$(cat)"
  if [ -n "$TOKEN" ]; then
    printf '%s' "$TOKEN" | docker login ghcr.io -u "${GHCR_USER:-github-actions}" --password-stdin >/dev/null
    trap 'docker logout ghcr.io >/dev/null 2>&1 || true' EXIT
  fi
fi

printf 'IMAGE_PREFIX=%s\nIMAGE_TAG=%s\n' "$IMAGE_PREFIX" "$IMAGE_TAG" > "$BASE/image.env.new"
mv "$BASE/image.env.new" "$BASE/image.env"

"$JT" "$ENV_NAME" pull --quiet
"$JT" "$ENV_NAME" --profile importer pull --quiet importer
"$JT" "$ENV_NAME" up -d --wait --remove-orphans

if [ "$ENV_NAME" = staging ]; then
  "$JT" "$ENV_NAME" exec -T backend flask --app wsgi seed
fi

docker image prune -f --filter "until=168h" >/dev/null
echo "Deployment $ENV_NAME: $IMAGE_TAG"
