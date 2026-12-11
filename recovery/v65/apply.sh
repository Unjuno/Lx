#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
if [ "$#" -ne 1 ]; then echo "Usage: bash apply.sh V64_DIRECTORY" >&2; exit 2; fi
cd "$1"
git apply --check "$here/index.patch"
git apply "$here/index.patch"
mkdir -p vendor/stablelib
cp "$here"/vendor/* vendor/stablelib/
node test-transfer-index.mjs
node test-transfer-raw.mjs
node test-request-receipt.mjs
bash scripts/build-worker.sh
node scripts/stamp-runtime.mjs
grep -Fx 'const l1BuildRuntimeDigest = "a7ad76387e94c963a02ad8cb5f9597218231132c4f2d4f99873c90232ae398de";' dist/server/index.js
node scripts/validate-artifact.mjs
