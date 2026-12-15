#!/bin/bash
set -euo pipefail
p="$1"; prev="$2"; cur="$3"; out="$4"; w="$p/wabt-native/bin"
cd "$cur"
echo 'Recovering the two previously accepted byte strings, not executing a guest'
sha256sum --check --status <<CHECK
dfa8486d4f0791785d2780ef9e69b8fdbce362990628bcf67a0be9858dc9ae21  $cur/meter137.py
de214b5d87e5417ac125d0aec8a3e9cc00e3c0970fea64447596d29bb1fd4503  $p/../.sites-checkout/fixtures/site-wasi/meter-wat.py
007614e8451b339e3908d9de8858894b57013349e463bcd19893ef4c2d9690e2  $w/wasm-strip
0665f017ce4c164b2115a487d5b3bf2bf4a466aebc1023db037099e7b6fca2f5  $w/wasm2wat
d391e7573bc1268dfc54b23312f5fa7950cffa956b16d4cfedb0ae19a09c36b1  $w/wat2wasm
7b00c92f24233ac8b4a9b5b6415124c2f5464830ee458788c89571dc07f4828c  $w/wasm-validate
CHECK
timeout 38s python -B "$prev/registration-only.py" "$p" "$prev"
sha256sum --check <<REG
7b3ab726dabf6346df68202348dd47f6e2556db8ab46df269f17a449878fc01f  $prev/registration.json
REG
timeout 65s python -B "$prev/pack.py" "$p" "$prev" > v2-zip.log
sha256sum --check <<ZIP2
83bf0c84bc7fcd23f26b7fc6cb35cb08490194ef91975382566252ce406d9634  $prev/python-lib-candidate.zip
ee75349d6241d257a17824583977886649d0fdf3c214b0244be9536819b23f61  $prev/python-lib-candidate.zip.gz
ZIP2
timeout 60s python -B ./pack.py "$p" "$cur" > v4-zip.log
sha256sum --check <<ZIP4
0de7855f5eee7fd9ea4c7bdefccd970d0a3b60b53079126ffdcfaf61b81a752d  python-lib-candidate.zip
b4ae65c80a80c7bf134a2a473f6c93770dfb749b4f7e0c4fd23369e313191471  python-lib-candidate.zip.gz
ZIP4
echo 'Exact historical Python ZIP recovered; native relink next'
timeout 220s python -B ./relink137.py "$p" "$cur" "$prev/registration.json"
timeout 35s "$w/wasm-strip" unmetered.wasm -o linked.wasm
sha256sum --check <<LINK
e307749493b2b4787940203edf423f7f6ee1edb705c803eb60a2414dfb0cbd2e  linked.wasm
LINK
echo 'Exact historical stripped Wasm input recovered; serial metering next'
test "$(df -B1 --output=avail . | tail -1)" -gt 2250000000
timeout 65s "$w/wasm2wat" --enable-all linked.wasm -o complete-direct.wat
test "$(stat -c %s complete-direct.wat)" -eq 1025924144
sha256sum --check <<DIRECT
7dd63f119d37534cb468115d223bf13bdb5a10968d85d10776c282ac21fb4ac7  complete-direct.wat
DIRECT
timeout 130s python -B ./meter137.py complete-direct.wat metered-shared.wat
rm -- complete-direct.wat
timeout 80s "$w/wat2wasm" --enable-all metered-shared.wat -o metered.wasm
timeout 30s "$w/wasm-validate" --enable-all metered.wasm
test "$(stat -c %s metered.wasm)" -eq 59621439
sha256sum --check <<FINAL
57725f4dbeb6cff303383e0ed5823f57bd3b3c0298b915ee5d8c8e65370a7db7  metered.wasm
FINAL
rm -- metered-shared.wat
test ! -e "$out/lx-highs-fft-57725f4d.wasm.gz"
gzip -n -6 -c -- metered.wasm > "$out/lx-highs-fft-57725f4d.wasm.gz"
cp -- python-lib-candidate.zip.gz "$out/lx-highs-fft-0de7855f.zip.gz"
cd "$out"
sha256sum --check <<GZIP
bcfabf7a203dcbceb54b05764e6a9519470b60cbb84ddc6edd2153c60234bb0c  lx-highs-fft-57725f4d.wasm.gz
b4ae65c80a80c7bf134a2a473f6c93770dfb749b4f7e0c4fd23369e313191471  lx-highs-fft-0de7855f.zip.gz
GZIP
for f in native-link-evidence.json zip-evidence.json registration.json weak-final.log libhighs.members.sha256.json meter137.py; do
 cp -- "$cur/$f" .
done
echo 'RECOVERY_PASS: both exact previously verified bits recovered and statically validated; zero guest dispatches.'
