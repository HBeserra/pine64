#!/bin/bash
# Cada modo: 7 s parado + 7 s com CPU e RAM ocupadas. ~30 s no total.
cd "$(dirname "$0")"
i=0
while read -r clk ht; do
	i=$((i+1)); echo "== $i quadrado(s): clock=$clk htotal=$ht"
	python3 teste-modo.py "$clk" "$ht" 12 "$i" & t=$!
	sleep 8; echo "   carga ligada"
	for _ in 1 2 3 4; do timeout 7 dd if=/dev/zero of=/dev/null bs=16M 2>/dev/null & done
	wait
done <<L
83500 2191
83500 2629
L
wait
