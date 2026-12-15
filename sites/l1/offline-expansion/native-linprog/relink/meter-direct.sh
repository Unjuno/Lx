#!/bin/bash
set -euo pipefail
p="$1"; o="$2"; w="$p/wabt-native/bin"
cd "$o"
test ! -e opt.wasm
test "$(stat -c %s linked.wasm)" = 61183556
sha256sum --check --status <<CHECK
0665f017ce4c164b2115a487d5b3bf2bf4a466aebc1023db037099e7b6fca2f5  $w/wasm2wat
d391e7573bc1268dfc54b23312f5fa7950cffa956b16d4cfedb0ae19a09c36b1  $w/wat2wasm
7b00c92f24233ac8b4a9b5b6415124c2f5464830ee458788c89571dc07f4828c  $w/wasm-validate
de214b5d87e5417ac125d0aec8a3e9cc00e3c0970fea64447596d29bb1fd4503  $p/../.sites-checkout/fixtures/site-wasi/meter-wat.py
CHECK
echo 'Binaryen timeout 210s; clean direct metering of already linked/stripped command, no meter or policy relaxation'
timeout 50s "$w/wasm2wat" --enable-all linked.wasm -o raw-direct.wat
stat -c '%n %s' raw-direct.wat
timeout 70s python -B "$p/../.sites-checkout/fixtures/site-wasi/meter-wat.py" raw-direct.wat metered-direct.wat
timeout 65s "$w/wat2wasm" --enable-all metered-direct.wat -o metered.wasm
timeout 25s "$w/wasm-validate" --enable-all metered.wasm
test "$(stat -c %s metered.wasm)" -lt 67108864
stat -c '%n %s' metered.wasm
# SHA marker appears only following successful validation and size check.
sha256sum unmetered.wasm linked.wasm metered.wasm
rm -- raw-direct.wat metered-direct.wat
