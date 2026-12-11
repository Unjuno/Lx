#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
src="$PWD"
if [ "$#" -ne 2 ]; then echo "Usage: bash recovery/restore-v54.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY" >&2; exit 2; fi
mkdir -p "$2"; dest=$(realpath "$2")
bash recovery/restore-v52.sh "$1" "$dest"
python3 "$src/recovery/v54/restore-delta.py" "$src/recovery/v54" "$dest"
python3 "$src/recovery/v49/replace-catalog.py" "$dest/runner-diagnostics.mjs" "$src/recovery/v54/source/runner-diagnostics.mjs" "$dest/dist/server/index.js"
cp -a "$src/recovery/v54/source/." "$dest/"
cp "$src/recovery/v54/smoke-v54.mjs" "$dest/recovery/v43/"
cd "$dest"
node scripts/add-site-wasi.mjs
node scripts/stamp-runtime.mjs
node scripts/validate-artifact.mjs
head -1 dist/server/index.js | grep -Fx 'const l1BuildRuntimeDigest = "314bb1da1a442fdcb7c328ef87fa56e8bb30b1d432008ee7be792f47dea82df3";'
node recovery/v43/smoke-v54.mjs "$src/recovery/v54/canary.py"
