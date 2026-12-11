#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
src="$PWD"
if [ "$#" -ne 2 ]; then echo "Usage: bash recovery/restore-v58.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY" >&2; exit 2; fi
mkdir -p "$2"; dest=$(realpath "$2")
bash recovery/restore-v57.sh "$1" "$dest"
cd "$dest"
printf '%s  %s\n' "$(cat "$src/recovery/v58/v57-worker.sha256")" 'dist/server/index.js' | sha256sum -c -
git apply --no-index "$src/recovery/v58/worker.patch"
cp -a "$src/recovery/v58/source/." "$dest/"
cp "$src/recovery/v58/smoke-v58.mjs" "$dest/recovery/v43/"
node scripts/add-site-wasi.mjs
node scripts/stamp-runtime.mjs
node scripts/validate-artifact.mjs
node test-runtime-suffix.mjs
head -1 dist/server/index.js | grep -Fx 'const l1BuildRuntimeDigest = "d64ff9770086be1090ab122be3ebf119797f962afa794dc94b799921354c9d95";'
node recovery/v43/smoke-v58.mjs "$src/recovery/v58/canary.py"
