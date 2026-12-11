#!/usr/bin/env bash
# Erstausstellung der Zertifikate (einmalig, bevor der Proxy das erste Mal startet;
# Port 80 muss frei sein und beide Domains müssen schon auf den Server zeigen).
# Danach erneuert der certbot-Container sie selbst.
set -euo pipefail
cd "$(dirname "$0")"
set -a; . ./.env; set +a
: "${PROD_DOMAIN:?}" "${STAGING_DOMAIN:?}" "${LETSENCRYPT_EMAIL:?}"

for domain in "$PROD_DOMAIN" "$STAGING_DOMAIN"; do
  docker compose run --rm -p 80:80 --entrypoint certbot certbot \
    certonly --standalone --non-interactive --agree-tos -m "$LETSENCRYPT_EMAIL" \
    --cert-name "$domain" -d "$domain" "$@"
done
