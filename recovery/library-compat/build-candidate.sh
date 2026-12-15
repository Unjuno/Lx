#!/usr/bin/env bash
# Local build only. Restore into a new directory using restore-v68.sh first.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
if [[ $# != 1 ]]; then
  echo "Usage: bash build-candidate.sh RESTORED_V68_DIRECTORY" >&2
  exit 2
fi
dest="$(realpath "$1")"
# The destination must be a disposable, freshly restored v68 checkout.
python3 "$here/apply_resources.py" "$dest" --check
python3 "$here/apply_resources.py" "$dest"
python3 "$here/apply_dataset_dependencies.py" "$dest" --check
python3 "$here/apply_dataset_dependencies.py" "$dest"
cd "$dest"
bash scripts/build-worker.sh
cp fixtures/site-wasi/site-wasi-runtime.mjs dist/server/wasi/site-wasi-runtime.mjs
node scripts/stamp-runtime.mjs
node scripts/validate-artifact.mjs
node test-inline-dependencies.mjs
node test-start-ledger.mjs
node test-terminal-receipt.mjs
node test-request-receipt.mjs
node test-ops-dashboard.mjs
node test-transfer-index-256.mjs
