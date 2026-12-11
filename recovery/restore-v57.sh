#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
src="$PWD"
if [ "$#" -ne 2 ]; then echo "Usage: bash recovery/restore-v57.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY" >&2; exit 2; fi
mkdir -p "$2"; dest=$(realpath "$2")
bash recovery/restore-v56.sh "$1" "$dest"
cd "$dest"
printf '%s  %s\n' "$(cat "$src/recovery/v57/v56-worker.sha256")" 'dist/server/index.js' | sha256sum -c -
git apply --no-index "$src/recovery/v57/worker.patch"
cp -a "$src/recovery/v57/source/." "$dest/"
node scripts/add-site-wasi.mjs
node scripts/stamp-runtime.mjs
node scripts/validate-artifact.mjs
node test-runner-diagnostics.mjs
head -1 dist/server/index.js | grep -Fx 'const l1BuildRuntimeDigest = "7341df981830f345851fd14b5b403dad736b9f5ac62836e969ce06fb56880c04";'
