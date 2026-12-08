#!/usr/bin/env bash
# Enables the Pine64 7" DSI LCD + GT911 touch overlay on Armbian.
# Run on the board as root, then reboot.
set -euo pipefail

ENV_FILE=/boot/armbianEnv.txt
OVERLAY=pine64-7inch-lcd

[[ $EUID -eq 0 ]] || { echo "Run as root (sudo)." >&2; exit 1; }
[[ -f $ENV_FILE ]] || { echo "$ENV_FILE not found: is this Armbian?" >&2; exit 1; }

dtbo=$(find /boot/dtb/ -name "sun50i-a64-${OVERLAY}.dtbo" 2>/dev/null | head -n1)
if [[ -z $dtbo ]]; then
	echo "Overlay sun50i-a64-${OVERLAY}.dtbo is not shipped with this kernel." >&2
	echo "Build it from ../overlay: see the \"Plano B\" section of the README." >&2
	exit 1
fi

cp -n "$ENV_FILE" "${ENV_FILE}.bak"

if grep -q '^overlays=' "$ENV_FILE"; then
	grep -Eq "^overlays=.*\b${OVERLAY}\b" "$ENV_FILE" ||
		sed -i "s/^overlays=\(.*\)$/overlays=\1 ${OVERLAY}/" "$ENV_FILE"
else
	echo "overlays=${OVERLAY}" >>"$ENV_FILE"
fi
grep -q '^overlay_prefix=' "$ENV_FILE" || echo "overlay_prefix=sun50i-a64" >>"$ENV_FILE"

echo "Done. Current $ENV_FILE:"
cat "$ENV_FILE"
echo
echo "Reboot, then check: dmesg | grep -Ei 'dsi|feiyang|goodix'"
