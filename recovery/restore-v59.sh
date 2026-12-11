#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
src="$PWD"
if [ "$#" -ne 2 ]; then echo "Usage: bash recovery/restore-v59.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY" >&2; exit 2; fi
mkdir -p "$2"; dest=$(realpath "$2")
bash recovery/restore-v58.sh "$1" "$dest"
cd "$dest"
printf '%s  %s\n' "$(cat "$src/recovery/v59/v58-worker.sha256")" 'dist/server/index.js' | sha256sum -c -
git apply --no-index "$src/recovery/v59/worker.patch"
cp -a "$src/recovery/v59/source/." "$dest/"
node scripts/add-site-wasi.mjs
node scripts/stamp-runtime.mjs
node scripts/validate-artifact.mjs
node test-runner-diagnostics.mjs
head -1 dist/server/index.js | grep -Fx 'const l1BuildRuntimeDigest = "1f88937428f6298cb8a175012589864a82ce5f28649d5954b74ca4ac070ef23a";'
node recovery/v43/smoke-v58.mjs "$src/recovery/v59/canary.py"
