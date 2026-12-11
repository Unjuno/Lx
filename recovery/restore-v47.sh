#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
src="$PWD"
if [ "$#" -ne 2 ]; then echo "Usage: bash recovery/restore-v47.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY" >&2; exit 2; fi
mkdir -p "$2"; dest=$(realpath "$2")
bash recovery/restore-v43.sh "$1" "$dest"
python3 "$src/recovery/v47/restore-delta.py" "$src/recovery/v47" "$dest"
cp -a "$src/recovery/v47/source/." "$dest/"
cp "$src/recovery/v45/"{legacy-pins,move-legacy-data}.mjs "$dest/scripts/"
cp "$src/recovery/v47/"{canary.py,smoke-v47.mjs} "$dest/recovery/v43/"
mkdir -p "$dest/recovered/v45"
cp "$dest/dist/server/"{cpython-stdlib.bin,numpy-wheel.bin} "$dest/recovered/v45/"
cd "$dest"
sed '/^args=/,$d' scripts/build.sh | bash
node scripts/pack-legacy-binaries.mjs dist/server
node scripts/add-site-wasi.mjs
node scripts/move-legacy-data.mjs dist/server
node scripts/stamp-runtime.mjs
node scripts/validate-artifact.mjs
head -1 dist/server/index.js | grep -Fx 'const l1BuildRuntimeDigest = "c8be23c91dfb67bc3ea936707bab79729f8dfc4560510d95139590cbdc77e741";'
node recovery/v43/smoke-v47.mjs recovery/v43/canary.py
