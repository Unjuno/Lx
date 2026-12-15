#!/bin/bash
set -euo pipefail
p="$1"; o="$2"; w="$p/wabt-native/bin"
cd "$o"
sha256sum --check --status <<CHECK
007614e8451b339e3908d9de8858894b57013349e463bcd19893ef4c2d9690e2  $w/wasm-strip
8f25e9fd5db0fc5f210003aaa432922feb2e52d309e430def2f929e34da9466b  $p/binaryen-native-133/wasm-opt
0665f017ce4c164b2115a487d5b3bf2bf4a466aebc1023db037099e7b6fca2f5  $w/wasm2wat
d391e7573bc1268dfc54b23312f5fa7950cffa956b16d4cfedb0ae19a09c36b1  $w/wat2wasm
7b00c92f24233ac8b4a9b5b6415124c2f5464830ee458788c89571dc07f4828c  $w/wasm-validate
de214b5d87e5417ac125d0aec8a3e9cc00e3c0970fea64447596d29bb1fd4503  $p/../.sites-checkout/fixtures/site-wasi/meter-wat.py
CHECK
python -B - <<'PY'
from pathlib import Path
import hashlib,json
rec=json.loads(Path('native-link-evidence.json').read_text())
with open('unmetered.wasm','rb') as f:
 assert hashlib.file_digest(f,'sha256').hexdigest()==rec['unmetered_sha256']
assert rec['baseline_registered']==133 and rec['candidate_registered']==136
print("pinned raw link matches, beginning optimization",flush=True)
PY
timeout 35s "$w/wasm-strip" unmetered.wasm -o linked.wasm
stat -c '%n %s' linked.wasm
BINARYEN_CORES=2 timeout 210s "$p/binaryen-native-133/wasm-opt" --enable-sign-ext --enable-mutable-globals --enable-nontrapping-float-to-int --enable-simd --enable-bulk-memory --enable-bulk-memory-opt --enable-exception-handling --enable-reference-types --enable-multivalue --enable-extended-const -Oz linked.wasm -o opt.wasm
stat -c '%n %s' opt.wasm
timeout 55s "$w/wasm2wat" --enable-all opt.wasm -o raw.wat
timeout 55s python -B "$p/../.sites-checkout/fixtures/site-wasi/meter-wat.py" raw.wat metered.wat
timeout 55s "$w/wat2wasm" --enable-all metered.wat -o metered.wasm
timeout 25s "$w/wasm-validate" --enable-all metered.wasm
stat -c '%n %s' metered.wasm
sha256sum unmetered.wasm linked.wasm opt.wasm metered.wasm
# Two transient WAT files are this build's only large intermediate text, not shared inputs.
rm -- raw.wat metered.wat
