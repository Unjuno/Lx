#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
if [ "$#" -ne 1 ]; then echo "Usage: bash apply.sh V66_DIRECTORY" >&2; exit 2; fi
cd "$1"
git apply --check "$here/import.patch"
git apply "$here/import.patch"
node test-inline-dependencies.mjs
node test-transfer-index.mjs
node test-start-ledger.mjs
bash scripts/build-worker.sh
cp fixtures/site-wasi/site-wasi-runtime.mjs dist/server/wasi/site-wasi-runtime.mjs
node scripts/stamp-runtime.mjs
grep -Fx 'const l1BuildRuntimeDigest = "56dbb5ff8acfe7c9e526a461d56724b2680896101dc4107aa3e644316583c19b";' dist/server/index.js
node scripts/validate-artifact.mjs
