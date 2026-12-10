#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [ "$#" -ne 1 ]; then
  printf '%s\n' 'Usage: bash recovery/restore-v39.sh YOUR_PRIVATE_SITES_PROJECT_ID' >&2
  exit 2
fi
python3 recovery/restore.py --project-id "$1"
archive=fixtures/site-wasi/research-integrated.zip.gz
python3 scripts/pack-scipy-windows.py "$archive" recovery/upstream/scipy-1.18.1-windows.py "$archive.v39"
printf '%s  %s\n' f6242f10e55055bb12d99aaf4e162f89f6b88509e98f0d1680ef64f1f97c0720 "$archive.v39" | sha256sum -c -
mv "$archive.v39" "$archive"
bash scripts/rebuild-from-baseline.sh
head -1 dist/server/index.js | grep -Fx 'const l1BuildRuntimeDigest = "a1da09366c96608b636cf3758e83a235996ca5e14fe58a06efedbf557e27ae30";'
node recovery/smoke-v39.mjs
