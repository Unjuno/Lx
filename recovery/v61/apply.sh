#!/usr/bin/env bash
set -euo pipefail
src="$(cd "$(dirname "$0")" && pwd)"
cd "$1"
printf '%s  %s\n' "$(cat "$src/v59-worker.sha256")" 'dist/server/index.js' | sha256sum -c -
git apply --no-index "$src/worker.patch"
cp -a "$src/source/." .
cp "$src/smoke-v60.mjs" recovery/v43/
node scripts/add-site-wasi.mjs
node scripts/stamp-runtime.mjs
node scripts/validate-artifact.mjs
node test-artifact-result.mjs
head -1 dist/server/index.js | grep -Fx 'const l1BuildRuntimeDigest = "04ae7bbb67208a95229cdeb32a1eef9aaf9866926c5c65983097d913fa62fe40";'
node recovery/v43/smoke-v60.mjs "$src/plot.py"
