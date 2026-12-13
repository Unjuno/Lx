#!/usr/bin/env bash
# Local build only; never deploys. Use a freshly restored disposable v68 directory.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
if [[ $# != 1 ]]; then echo "Usage: bash build-general-candidate.sh RESTORED_V68_DIRECTORY" >&2; exit 2; fi
dest="$(realpath "$1")"
bash "$here/build-candidate.sh" "$dest"
python3 "$here/apply_general_execution.py" "$dest" --check
python3 "$here/apply_general_execution.py" "$dest"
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
