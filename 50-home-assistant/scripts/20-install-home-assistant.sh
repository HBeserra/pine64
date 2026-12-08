#!/usr/bin/env bash
# Installs Docker and runs Home Assistant Container (the only install method
# Home Assistant still supports on a generic aarch64 Linux).
set -euo pipefail

TZ_NAME=${TZ_NAME:-America/Sao_Paulo}
HA_CONFIG=${HA_CONFIG:-/opt/homeassistant/config}
HA_IMAGE=${HA_IMAGE:-ghcr.io/home-assistant/home-assistant:stable}

[[ $EUID -eq 0 ]] || { echo "Run as root (sudo)." >&2; exit 1; }

apt-get update
apt-get install -y docker.io zram-tools
systemctl enable --now docker

# The board has at most 2 GB of RAM: compressed swap keeps HA + browser alive.
cat >/etc/default/zramswap <<ZRAM
ALGO=zstd
PERCENT=75
ZRAM
systemctl restart zramswap || true

mkdir -p "$HA_CONFIG"
docker pull "$HA_IMAGE"
docker rm -f homeassistant 2>/dev/null || true
docker run -d \
	--name homeassistant \
	--restart unless-stopped \
	--network host \
	-e TZ="$TZ_NAME" \
	-v "$HA_CONFIG":/config \
	-v /run/dbus:/run/dbus:ro \
	"$HA_IMAGE"

echo "Home Assistant is starting. Open http://$(hostname -I | awk '{print $1}'):8123"
