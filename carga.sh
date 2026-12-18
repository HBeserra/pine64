#!/bin/bash
# Carga em etapas, ~45 s, com o backlight apagado. A ultima linha impressa diz onde caiu.
bl=/sys/class/backlight/backlight/brightness
[ "$(cat $bl)" = 0 ] || { echo "backlight aceso ($(cat $bl)); apague antes"; exit 1; }
estado() { echo "   up=$(cut -d' ' -f1 /proc/uptime)s freq=$(($(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq)/1000))MHz temp=$(($(cat /sys/class/thermal/thermal_zone0/temp)/1000))C"; }
sync
echo "repouso"; estado
for n in 1 2 3 4; do
	echo "CPU: $n nucleo(s)"
	for ((i=0; i<n; i++)); do timeout 8 bash -c 'while :; do :; done' & done
	sleep 4; estado; wait
done
echo "CPU + memoria: 4 nucleos"
for i in 1 2 3 4; do timeout 10 dd if=/dev/zero of=/dev/null bs=16M 2>/dev/null & done
sleep 5; estado; wait
echo "FIM: aguentou tudo"; estado
