#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
if [ "$#" -ne 1 ]; then echo "Usage: bash apply.sh V65_DIRECTORY" >&2; exit 2; fi
cd "$1"
git apply --check "$here/auto-index.patch"
git apply "$here/auto-index.patch"
node test-transfer-index.mjs
node test-transfer-raw.mjs
bash scripts/build-worker.sh
node scripts/stamp-runtime.mjs
grep -Fx 'const l1BuildRuntimeDigest = "ee306d111138f4956c5a31c8a15018ba63f20a282bbbfa2fd3061e1eef1d90eb";' dist/server/index.js
node scripts/validate-artifact.mjs
