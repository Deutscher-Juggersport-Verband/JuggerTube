#!/usr/bin/env bash
# Einmalige Einrichtung eines frischen Hetzner-Cloud-Servers (Ubuntu 24.04) als root:
#   bash setup-server.sh "<öffentlicher SSH-Schlüssel für GitHub Actions>"
# Richtet Docker, den Nutzer deploy, die Firewall, restic, die Verzeichnisse und die
# Cron-Jobs ein. Kann ohne Schaden erneut laufen. Weitere Schritte: deploy/README.md.
set -euo pipefail

DEPLOY_KEY="${1:?Öffentlicher SSH-Schlüssel für GitHub Actions fehlt}"
ROOT=/srv/juggertube
HERE="$(cd "$(dirname "$0")" && pwd)"

[ "$(id -u)" -eq 0 ] || { echo "Bitte als root ausführen" >&2; exit 1; }

export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get upgrade -y -q
apt-get install -y -q ca-certificates curl gnupg rsync ufw restic unattended-upgrades

# Docker (offizielles Repository)
if ! command -v docker >/dev/null; then
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
  . /etc/os-release
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu ${VERSION_CODENAME} stable" \
    > /etc/apt/sources.list.d/docker.list
  apt-get update -q
  apt-get install -y -q docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi
# Container-Logs begrenzen
if [ ! -f /etc/docker/daemon.json ]; then
  printf '{\n  "log-driver": "local",\n  "log-opts": {"max-size": "20m", "max-file": "5"}\n}\n' > /etc/docker/daemon.json
  systemctl restart docker
fi

# Nutzer deploy: führt Deployments (GitHub Actions per SSH) und Cron-Jobs aus
if ! id deploy >/dev/null 2>&1; then
  adduser --disabled-password --gecos "" deploy
fi
usermod -aG docker deploy
install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
touch /home/deploy/.ssh/authorized_keys
grep -qxF "$DEPLOY_KEY" /home/deploy/.ssh/authorized_keys || echo "$DEPLOY_KEY" >> /home/deploy/.ssh/authorized_keys
chown deploy:deploy /home/deploy/.ssh/authorized_keys
chmod 600 /home/deploy/.ssh/authorized_keys

# SSH nur mit Schlüssel
cat > /etc/ssh/sshd_config.d/10-juggertube.conf <<'CONF'
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin prohibit-password
CONF
systemctl reload ssh

# Firewall: nur SSH, HTTP, HTTPS
ufw default deny incoming
ufw default allow outgoing
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable

# Verzeichnisse
install -d -m 750 -o deploy -g deploy "$ROOT" "$ROOT/logs" "$ROOT/state" "$ROOT/proxy" \
  "$ROOT/production" "$ROOT/production/deploy" "$ROOT/staging" "$ROOT/staging/deploy"
# Proxy-Dateien und Skripte aus dem Repository (später aktualisiert GitHub Actions deploy/ je Umgebung)
cp -R "$HERE/proxy/." "$ROOT/proxy/"
for env in production staging; do
  cp "$HERE"/*.sh "$HERE/compose.yml" "$ROOT/$env/deploy/"
done
chown -R deploy:deploy "$ROOT"

# Cron-Jobs des Nutzers deploy
crontab -u deploy "$HERE/crontab"

# Logs der Cron-Jobs rotieren
cat > /etc/logrotate.d/juggertube <<CONF
$ROOT/logs/*.log {
  weekly
  rotate 8
  compress
  missingok
  notifempty
  copytruncate
}
CONF

echo "Fertig. Weiter mit deploy/README.md (Proxy, .env-Dateien, Zertifikate, Backup)."
