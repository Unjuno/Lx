#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
if [ "$#" -ne 1 ]; then echo "Usage: bash apply.sh V62_DIRECTORY" >&2; exit 2; fi
cd "$1"
git apply --check "$here/transfer.patch"
git apply "$here/transfer.patch"
node test-transfer-1m.mjs
node test-request-receipt.mjs
bash scripts/build-worker.sh
node scripts/stamp-runtime.mjs
grep -Fx 'const l1BuildRuntimeDigest = "2d2146baa292f7430ee292fc36b3d40fee054634ec9e8141580086dbbb13f2c4";' dist/server/index.js
node scripts/validate-artifact.mjs
