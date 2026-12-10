#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [ "$#" -ne 1 ]; then echo 'Usage: bash recovery/restore-v41.sh YOUR_PRIVATE_SITES_PROJECT_ID' >&2; exit 2; fi
python3 recovery/restore.py --project-id "$1"
a=fixtures/site-wasi/research-integrated.zip.gz
python3 scripts/pack-scipy-windows.py "$a" recovery/upstream/scipy-1.18.1-windows.py "$a.v39"
python3 recovery/apply-v41-delta.py
bash scripts/rebuild-from-baseline.sh
head -1 dist/server/index.js | grep -Fx 'const l1BuildRuntimeDigest = "59d1e52ed2d925a805d832628c52581ffe66f1e2b13604d93bda17e3f3fcdf02";'
node recovery/smoke-v41.mjs
