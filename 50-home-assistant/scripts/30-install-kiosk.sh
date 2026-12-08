#!/usr/bin/env bash
# Sets up a touch kiosk: cage (single-window Wayland compositor) + Chromium
# showing the Home Assistant dashboard on the 7" LCD, started at boot on tty1.
set -euo pipefail

KIOSK_URL=${KIOSK_URL:-http://localhost:8123}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

[[ $EUID -eq 0 ]] || { echo "Run as root (sudo)." >&2; exit 1; }

apt-get update
apt-get install -y --no-install-recommends \
	cage chromium libpam-systemd dbus-user-session \
	mesa-utils libgles2 fonts-noto-core curl

id kiosk &>/dev/null || useradd -m -s /bin/bash -G video,render,input kiosk

install -m 0755 "$HERE/ha-kiosk-browser" /usr/local/bin/ha-kiosk-browser
install -m 0644 "$HERE/ha-kiosk.service" /etc/systemd/system/ha-kiosk.service
echo "KIOSK_URL=$KIOSK_URL" >/etc/default/ha-kiosk

systemctl daemon-reload
systemctl disable --now getty@tty1.service || true
systemctl enable ha-kiosk.service
systemctl set-default graphical.target

echo "Kiosk installed. Start now with: systemctl start ha-kiosk"
