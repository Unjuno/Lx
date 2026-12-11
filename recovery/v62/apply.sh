#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
if [ "$#" -ne 1 ]; then echo "Usage: bash apply.sh V61_DIRECTORY" >&2; exit 2; fi
cd "$1"
git apply --check "$here/receipt.patch"
git apply "$here/receipt.patch"
node test-request-receipt.mjs
node test-start-ledger.mjs
node test-terminal-receipt.mjs
bash scripts/build-worker.sh
node scripts/stamp-runtime.mjs
grep -Fx 'const l1BuildRuntimeDigest = "c5e76379425c9eb6e517505190c197f136589e565b265f59fcaba642b0158bab";' dist/server/index.js
node scripts/validate-artifact.mjs
