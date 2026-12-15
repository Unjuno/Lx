#!/bin/bash
set -euo pipefail
p="$1"; o="$2"; m="$3"; w="$p/wabt-native/bin"
old=/tmp/lx-linprog-link-v2-20261215/linked.wasm
cd "$o"
test ! -e metered.wasm
test ! -e shared-proof.wat
test ! -e lp-result.log
# This was only a partial scratch file from my explicitly stopped proof process, not a release artifact.
rm -f -- proof-golden.wat
test "$(df -B1 --output=avail . | tail -1)" -gt 1200000000
sha256sum --check --status <<CHECK
dfa8486d4f0791785d2780ef9e69b8fdbce362990628bcf67a0be9858dc9ae21  $m
0665f017ce4c164b2115a487d5b3bf2bf4a466aebc1023db037099e7b6fca2f5  $w/wasm2wat
d391e7573bc1268dfc54b23312f5fa7950cffa956b16d4cfedb0ae19a09c36b1  $w/wat2wasm
7b00c92f24233ac8b4a9b5b6415124c2f5464830ee458788c89571dc07f4828c  $w/wasm-validate
f0e567b8540a87de3f390e3c54515567d2cbe36ca0c162a0968e699bc5a57d4f  $old
CHECK
timeout 112s "$w/wasm2wat" --enable-all "$old" | timeout 112s python -B "$m" /dev/stdin shared-proof.wat
timeout 65s "$w/wat2wasm" --enable-all shared-proof.wat -o shared-proof.wasm
timeout 25s "$w/wasm-validate" --enable-all shared-proof.wasm
sha256sum --check <<GOLD
f21e0d1d0ce6b40c1ffdb7c725009c1d747f3b1ff5dfd314b8d86a4e12e9604d  shared-proof.wasm
GOLD
cmp -s -- shared-proof.wasm /tmp/lx-linprog-link-v2-20261215/metered.wasm
echo 'PASS byte-identical to the complete prior accepted metered HiGHS command'
stat -c '%n %s' shared-proof.wasm
sha256sum shared-proof.wasm
rm -- shared-proof.wat
