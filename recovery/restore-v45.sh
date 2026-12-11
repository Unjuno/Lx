#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
src="$PWD"
if [ "$#" -ne 2 ]; then echo "Usage: bash recovery/restore-v45.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY" >&2; exit 2; fi
mkdir -p "$2"
dest=$(realpath "$2")
bash recovery/restore-v43.sh "$1" "$dest"
install -d "$dest/recovered/v45"
cp "$dest/dist/server/"{cpython-stdlib.bin,numpy-wheel.bin} "$dest/recovered/v45/"
mkdir -p "$dest/scripts"
cp "$src/recovery/v45/"{legacy-pins,move-legacy-data}.mjs "$dest/scripts/"
cd "$dest"
node scripts/move-legacy-data.mjs dist/server
node scripts/stamp-runtime.mjs
node scripts/validate-artifact.mjs
head -1 dist/server/index.js | grep -Fx 'const l1BuildRuntimeDigest = "e4d3136c3f1b2ba3842418feb0698a65cb7bc83f80ee4364518988f5c21e65e9";'
node "$src/recovery/v45/test-legacy.mjs" dist/server recovered/v45
