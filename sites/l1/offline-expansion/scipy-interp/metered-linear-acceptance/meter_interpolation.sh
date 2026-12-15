#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 3 ]; then
    echo "usage: meter_interpolation.sh ARCHIVED_PREFLIGHT RAW_CANDIDATE NEW_OUTPUT_DIR" >&2
    exit 2
fi
root="$(realpath "$1")"
raw="$(realpath "$2")"
out="$(realpath -m "$3")"
case "$out/" in "$root/"*) echo "refusing output in archived inputs" >&2; exit 2;; esac
mkdir "$out"
pin() { printf '%s  %s\n' "$1" "$2" | sha256sum --check --strict -; }
pin 39d66a65b3aa26d4b7f8b2ae8b258e572fcbc397a902f3a6b1018607b8fc9c86 "$raw"
pin de214b5d87e5417ac125d0aec8a3e9cc00e3c0970fea64447596d29bb1fd4503 "$root/meter-wat-anonymous.py"
bin="$root/wabt-native/bin"
pin 0665f017ce4c164b2115a487d5b3bf2bf4a466aebc1023db037099e7b6fca2f5 "$bin/wasm2wat"
pin d391e7573bc1268dfc54b23312f5fa7950cffa956b16d4cfedb0ae19a09c36b1 "$bin/wat2wasm"
pin 7b00c92f24233ac8b4a9b5b6415124c2f5464830ee458788c89571dc07f4828c "$bin/wasm-validate"
pin 007614e8451b339e3908d9de8858894b57013349e463bcd19893ef4c2d9690e2 "$bin/wasm-strip"
"$bin/wasm-validate" --enable-all "$raw"
"$bin/wasm2wat" --enable-all --no-debug-names "$raw" |
    python3 -B "$root/meter-wat-anonymous.py" /dev/stdin /dev/fd/3 3>&1 >"$out/meter-counts.txt" |
    "$bin/wat2wasm" --enable-all - -o "$out/candidate.metertmp.wasm"
"$bin/wasm-strip" "$out/candidate.metertmp.wasm" -o "$out/candidate.metered.wasm"
"$bin/wasm-validate" --enable-all "$out/candidate.metered.wasm"
test "$(stat -c %s "$out/candidate.metered.wasm")" -le 67108864
sha256sum "$out/candidate.metered.wasm"
stat -c '%n %s' "$out/candidate.metered.wasm"
cat "$out/meter-counts.txt"

