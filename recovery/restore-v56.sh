#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
src="$PWD"
if [ "$#" -ne 2 ]; then echo "Usage: bash recovery/restore-v56.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY" >&2; exit 2; fi
mkdir -p "$2"; dest=$(realpath "$2")
bash recovery/restore-v54.sh "$1" "$dest"
python3 "$src/recovery/v56/restore-delta.py" "$src/recovery/v56" "$dest"
python3 "$src/recovery/v49/replace-catalog.py" "$dest/runner-diagnostics.mjs" "$src/recovery/v56/source/runner-diagnostics.mjs" "$dest/dist/server/index.js"
cp -a "$src/recovery/v56/source/." "$dest/"
cp "$src/recovery/v56/smoke-v56.mjs" "$dest/recovery/v43/"
cd "$dest"
node scripts/add-site-wasi.mjs
node scripts/stamp-runtime.mjs
node scripts/validate-artifact.mjs
head -1 dist/server/index.js | grep -Fx 'const l1BuildRuntimeDigest = "fa278b39bfb3e1a28297e51d77c511af8616930c55b0ef5966ae878694b38022";'
node recovery/v43/smoke-v56.mjs "$src/recovery/v56/canary.py"
