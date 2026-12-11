#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
src="$PWD"
if [[ $# != 3 ]]; then
 echo "Usage: bash recovery/restore-v68.sh PRIVATE_PROJECT_ID NEW_EMPTY_DIRECTORY VERIFIED_FLEET_SUFFIX" >&2
 exit 2
fi
suffix="$3"
[[ "$suffix" =~ ^[a-z0-9]+(-[a-z0-9]+)*\.chatgpt\.site$ ]] || { echo "Invalid verified fleet suffix" >&2; exit 2; }
mkdir -p "$2"
dest="$(realpath "$2")"
bash recovery/restore-v67.sh "$1" "$dest"
cd "$dest"
git apply "$src/recovery/v68/ops.patch"
cp -a "$src/recovery/v68/source/." .
sed "s/@@LX_FLEET_SUFFIX@@/$suffix/g" ops-dashboard.html.in > ops-dashboard.html
rm ops-dashboard.html.in
bash scripts/build-worker.sh
cp fixtures/site-wasi/site-wasi-runtime.mjs dist/server/wasi/site-wasi-runtime.mjs
node scripts/stamp-runtime.mjs
node scripts/validate-artifact.mjs
node scripts/test-ops-artifact.mjs
node test-ops-dashboard.mjs
node test-transfer-index-256.mjs
