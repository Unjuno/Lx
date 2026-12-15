#!/bin/sh
# sh meter-once.sh PINNED_WABT_BIN RAW_WASM NEW_OUTPUT_DIRECTORY
set -eu
root=$(CDPATH='' cd -- "$(dirname "$0")" && pwd)
bin=$1; raw=$2; out=$3
check() { printf '%s  %s\n' "$1" "$2" | sha256sum -c -; }
check 0665f017ce4c164b2115a487d5b3bf2bf4a466aebc1023db037099e7b6fca2f5 "$bin/wasm2wat"
check d391e7573bc1268dfc54b23312f5fa7950cffa956b16d4cfedb0ae19a09c36b1 "$bin/wat2wasm"
check 7b00c92f24233ac8b4a9b5b6415124c2f5464830ee458788c89571dc07f4828c "$bin/wasm-validate"
check 38ac16d0773837c2bf5c9f9d2e90e76281da696883b2a7409c6eb3a2539a9741 "$root/meter.py"
test "$(wc -c < "$raw")" -le 1048576
mkdir "$out"
run() { /usr/bin/timeout --kill-after=1s 8s "$@"; }
run "$bin/wasm-validate" --enable-exceptions "$raw"
run "$bin/wasm2wat" --enable-exceptions --no-debug-names "$raw" -o "$out/original.wat"
run python3 -I -B "$root/meter.py" "$raw" "$out/original.wat" "$out/metered.wat" > "$out/meter.json"
run "$bin/wat2wasm" --enable-exceptions "$out/metered.wat" -o "$out/tree.metered.wasm"
run "$bin/wasm-validate" --enable-exceptions "$out/tree.metered.wasm"
run "$bin/wasm2wat" --enable-exceptions --no-debug-names "$out/tree.metered.wasm" -o "$out/readback.wat"
sha256sum "$out/tree.metered.wasm" "$out/meter.json"
cat "$out/meter.json"
