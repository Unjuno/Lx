#!/bin/bash
set -euo pipefail
r="$1"; out="$2"; baseline="$3"; table="$4"; w="$5"
cd "$out"
test ! -e candidate-stripped.wasm && test ! -e candidate-metered.wasm
sha256sum --check --status <<CHECK
85c8112099fbebbce9987123ff6d624eac77b3593aa8ed9e9f74d1b78097f656  candidate-unmetered.wasm
dfa8486d4f0791785d2780ef9e69b8fdbce362990628bcf67a0be9858dc9ae21  $r/canonical_meter.py
fd49f2ba40be693ff8ab583e2fb20c6d187ed98b67c2cfeb5a945bc187936f84  $r/binary_meter.py
57725f4dbeb6cff303383e0ed5823f57bd3b3c0298b915ee5d8c8e65370a7db7  $baseline
7ed6d27ebcba673218ec86ff64573768462befde1adf177775883340fa5101d2  $table
007614e8451b339e3908d9de8858894b57013349e463bcd19893ef4c2d9690e2  $w/wasm-strip
0665f017ce4c164b2115a487d5b3bf2bf4a466aebc1023db037099e7b6fca2f5  $w/wasm2wat
d391e7573bc1268dfc54b23312f5fa7950cffa956b16d4cfedb0ae19a09c36b1  $w/wat2wasm
7b00c92f24233ac8b4a9b5b6415124c2f5464830ee458788c89571dc07f4828c  $w/wasm-validate
da2ecdb49478f65a4ccf9165a775e6f63920f5691d7d2242ed54265a1d59224d  $w/wasm-objdump
CHECK
printf '%s\n' strip-start
timeout 50s "$w/wasm-strip" candidate-unmetered.wasm -o candidate-stripped.wasm
timeout 50s "$w/wasm-validate" --enable-all candidate-stripped.wasm
timeout 100s python3 -I -B "$r/verify_static.py" pre "$r/binary_meter.py" "$baseline" candidate-stripped.wasm "$table" "$w/wasm-objdump" | tee pre-meter-abi.json
test "$(df -B1 --output=avail /tmp | tail -1)" -gt 2400000000
temp="$(mktemp -d /tmp/lx-stats-146-canonical.XXXXXX)"
printf 'meter_temp=%s\n' "$temp"
printf '%s\n' wat-disassembly-start
timeout 120s "$w/wasm2wat" --enable-all candidate-stripped.wasm -o "$temp/raw.wat"
stat -c '%s %n' "$temp/raw.wat"
sha256sum "$temp/raw.wat" > raw-wat.sha256
printf '%s\n' canonical-meter-start
timeout 150s python3 -I -B "$r/canonical_meter.py" "$temp/raw.wat" "$temp/metered.wat" | tee canonical-meter.log
rm -- "$temp/raw.wat"
stat -c '%s %n' "$temp/metered.wat"
sha256sum "$temp/metered.wat" > metered-wat.sha256
printf '%s\n' wat-assembly-start
timeout 125s "$w/wat2wasm" --enable-all "$temp/metered.wat" -o candidate-metered.wasm
timeout 45s "$w/wasm-validate" --enable-all candidate-metered.wasm
rm -- "$temp/metered.wat"
rmdir -- "$temp"
printf '%s\n' static-final-start
timeout 170s python3 -I -B "$r/verify_static.py" final "$r/binary_meter.py" "$baseline" candidate-stripped.wasm "$table" "$w/wasm-objdump" candidate-metered.wasm --meter-log canonical-meter.log | tee metered-static.json
sha256sum candidate-stripped.wasm candidate-metered.wasm
