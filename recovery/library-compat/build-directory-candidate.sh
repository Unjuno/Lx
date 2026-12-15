#!/usr/bin/env bash
# Local build only. Never deploys. Use a new disposable v68 restore.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
if [[ $# != 1 ]]; then echo "Usage: bash build-directory-candidate.sh RESTORED_V68_DIRECTORY" >&2; exit 2; fi
dest="$(realpath "$1")"
bash "$here/build-named-io-candidate.sh" "$dest"
python3 "$here/apply_directory_dependencies.py" "$dest" --check
python3 "$here/apply_directory_dependencies.py" "$dest"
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
