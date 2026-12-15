#!/usr/bin/env bash
# Local, trusted copies only. No live storage, uploads, deployment, or network.
set -euo pipefail
if [[ $# -ne 2 ]]; then echo 'Usage: bash build.sh TRUSTED_HELD_WORKER NEW_DIRECTORY' >&2; exit 2; fi
here="$(cd "$(dirname "$0")" && pwd)"
node "$here/prepare.mjs" "$1" "$2"
cd "$2"
bash scripts/build-worker.sh
node scripts/stamp-runtime.mjs
node scripts/validate-artifact.mjs
for test in runner numeric script execution-manifest start-ledger terminal-receipt request-receipt inline-dependencies ops-dashboard transfer-index-256; do
  node "test-$test.mjs"
done
node scripts/test-ops-artifact.mjs
