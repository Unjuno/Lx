#!/bin/bash
set -euo pipefail
p="$1"; o="$2"; m="$3"; source="$4"; w="$p/wabt-native/bin"
cd "$o"
test ! -e metered.wasm
test ! -e lp-result.log
test ! -e guest-gate-claimed
grep -Fxq 'PASS byte-identical to the complete prior accepted metered HiGHS command' shared-proof.log
cmp -s -- shared-proof.wasm /tmp/lx-linprog-link-v2-20261215/metered.wasm
sha256sum --check --status <<CHECK
dfa8486d4f0791785d2780ef9e69b8fdbce362990628bcf67a0be9858dc9ae21  $m
0665f017ce4c164b2115a487d5b3bf2bf4a466aebc1023db037099e7b6fca2f5  $w/wasm2wat
d391e7573bc1268dfc54b23312f5fa7950cffa956b16d4cfedb0ae19a09c36b1  $w/wat2wasm
7b00c92f24233ac8b4a9b5b6415124c2f5464830ee458788c89571dc07f4828c  $w/wasm-validate
e307749493b2b4787940203edf423f7f6ee1edb705c803eb60a2414dfb0cbd2e  linked.wasm
0de7855f5eee7fd9ea4c7bdefccd970d0a3b60b53079126ffdcfaf61b81a752d  python-lib-candidate.zip
f21e0d1d0ce6b40c1ffdb7c725009c1d747f3b1ff5dfd314b8d86a4e12e9604d  shared-proof.wasm
0eb9ed06005d70de5be0b60075dd18ac760d2de6bb475d1657e8d30c00c96f50  $source
CHECK
grep -Fq 'ValueError: missing final module closer' meter.log
test "$(stat -c %s metered-shared.wat)" -eq 621593993
{ stat -c '%n %s' metered-shared.wat; sha256sum metered-shared.wat; tail -c 180 metered-shared.wat; } > partial-pipe-evidence.log
rm -- metered-shared.wat
test "$(df -B1 --output=avail . | tail -1)" -gt 2250000000
{
 echo 'Full prior exact parity certificate accepted; serial verified full WAT → unchanged shared meter → assembly'
 # Do not overlap the WABT disassembler with the stream writer. Prove complete input first.
 timeout 65s "$w/wasm2wat" --enable-all linked.wasm -o complete-direct.wat
 test "$(stat -c %s complete-direct.wat)" -eq 1025924144
 sha256sum --check <<DIRECT
7dd63f119d37534cb468115d223bf13bdb5a10968d85d10776c282ac21fb4ac7  complete-direct.wat
DIRECT
 timeout 115s python -B "$m" complete-direct.wat metered-shared.wat
 # Reclaim this regenerable staged file before the memory-intensive assembler.
 rm -- complete-direct.wat
 timeout 70s "$w/wat2wasm" --enable-all metered-shared.wat -o metered.wasm
 timeout 30s "$w/wasm-validate" --enable-all metered.wasm
 test "$(stat -c %s metered.wasm)" -lt 67108864
 stat -c '%n %s' metered.wasm
 sha256sum unmetered.wasm linked.wasm metered.wasm
 rm -- metered-shared.wat
} 2>&1 | tee -a meter.log
# Claim the single guest gate only after the valid artifact and observed SHA exist.
mkdir -m 700 guest-gate-claimed
timeout 45s node ./verify_candidate.mjs "$p/../.sites-checkout/fixtures/site-wasi" "$o" "$source" 2>&1 | tee lp-result.log
