#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
src="$PWD"
if [ "$#" -ne 2 ]; then echo "Usage: bash recovery/restore-v49.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY" >&2; exit 2; fi
mkdir -p "$2"; dest=$(realpath "$2")
bash recovery/restore-v47.sh "$1" "$dest"
python3 "$src/recovery/v49/restore-delta.py" "$src/recovery/v49" "$dest"
python3 "$src/recovery/v49/replace-catalog.py" "$dest/runner-diagnostics.mjs" "$src/recovery/v49/source/runner-diagnostics.mjs" "$dest/dist/server/index.js"
cp -a "$src/recovery/v49/source/." "$dest/"
cp "$src/recovery/v49/"{canary.py,smoke-v49.mjs} "$dest/recovery/v43/"
cd "$dest"
node scripts/add-site-wasi.mjs
node scripts/stamp-runtime.mjs
node scripts/validate-artifact.mjs
head -1 dist/server/index.js | grep -Fx 'const l1BuildRuntimeDigest = "d4014904b6344ae9e9a5e3e2e53f6cffd1e66c85a0f44b907e8e3e70b5f3ce1b";'
node recovery/v43/smoke-v49.mjs recovery/v43/canary.py
