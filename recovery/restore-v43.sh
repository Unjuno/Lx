#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
src="$PWD"
if [ "$#" -ne 2 ]; then echo "Usage: bash recovery/restore-v43.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY" >&2; exit 2; fi
id="$1"; mkdir -p "$2"; dest=$(realpath "$2")
[[ -z $(ls -A "$dest") ]] || { echo "The destination must be empty" >&2; exit 1; }
command -v zstd >/dev/null
command -v node >/dev/null
git archive HEAD -- '*.mjs' '*.py' scripts fixtures recovery/restore.py recovery/manifest.json recovery/parts recovery/upstream recovery/v41-parts recovery/v41-delta.json recovery/apply-v41-delta.py recovery/v43/smoke-v43.mjs recovery/v43/matplotlib-canary.py | tar -xf - -C "$dest"
cd "$dest"
python3 recovery/restore.py --project-id "$id"
a=fixtures/site-wasi/research-integrated.zip.gz
python3 scripts/pack-scipy-windows.py "$a" recovery/upstream/scipy-1.18.1-windows.py "$a.v39"
python3 recovery/apply-v41-delta.py
python3 "$src/recovery/v43/restore-parts.py" "$src/recovery/v43" "$dest"
cp -a "$src/recovery/v43/source/." "$dest/"
bash scripts/rebuild-from-baseline.sh
head -1 dist/server/index.js | grep -Fx 'const l1BuildRuntimeDigest = "3148f908fc48c22eaec7aed3ea4b9e8bc3231a07a9559fef299823902437e500";'
node recovery/v43/smoke-v43.mjs
