#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
src="$PWD"
if [ "$#" -ne 2 ]; then echo "Usage: bash recovery/restore-v52.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY" >&2; exit 2; fi
mkdir -p "$2"; dest=$(realpath "$2")
bash recovery/restore-v49.sh "$1" "$dest"
python3 "$src/recovery/v52/restore-delta.py" "$src/recovery/v52" "$dest"
python3 "$src/recovery/v49/replace-catalog.py" "$dest/runner-diagnostics.mjs" "$src/recovery/v52/source/runner-diagnostics.mjs" "$dest/dist/server/index.js"
cp -a "$src/recovery/v52/source/." "$dest/"
cp "$src/recovery/v52/smoke-v52.mjs" "$dest/recovery/v43/"
cd "$dest"
node scripts/add-site-wasi.mjs
node scripts/stamp-runtime.mjs
node scripts/validate-artifact.mjs
head -1 dist/server/index.js | grep -Fx 'const l1BuildRuntimeDigest = "b508854132269ba67dde7d7c47e15b1640fadb218804d6df2259bf5714759d22";'
node recovery/v43/smoke-v52.mjs "$src/recovery/v52/canary.py"
