#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
if [ "$#" -ne 1 ]; then echo "Usage: bash apply.sh V63_DIRECTORY" >&2; exit 2; fi
cd "$1"
git apply --check "$here/raw.patch"
git apply "$here/raw.patch"
node test-transfer-raw.mjs
node test-transfer-1m.mjs
node test-request-receipt.mjs
bash scripts/build-worker.sh
node scripts/stamp-runtime.mjs
grep -Fx 'const l1BuildRuntimeDigest = "cf5cf7ca34e8e8e6580e42867d01e5a1fb1e068d8af2fe7bc7bcc8920050a346";' dist/server/index.js
node scripts/validate-artifact.mjs
