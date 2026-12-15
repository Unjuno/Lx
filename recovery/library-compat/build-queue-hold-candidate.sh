#!/usr/bin/env bash
# Offline overlay only. Pass a fresh disposable copy of a local v68 restore or named-output candidate.
set -euo pipefail
if [[ $# != 1 ]]; then echo "Usage: bash build-queue-hold-candidate.sh DISPOSABLE_WORKER_DIRECTORY" >&2; exit 2; fi
here="$(cd "$(dirname "$0")" && pwd)"
cd "$1"
test -f dist/server/index.js && test -f scripts/build-worker.sh && test -f scripts/stamp-runtime.mjs || exit 2
git apply --no-index --whitespace=error --check "$here/queue-hold.patch"
git apply --no-index --whitespace=error "$here/queue-hold.patch"
bash scripts/build-worker.sh
node scripts/stamp-runtime.mjs
node scripts/validate-artifact.mjs
node test-execution-manifest.mjs
node test-start-ledger.mjs
node test-terminal-receipt.mjs
node test-request-receipt.mjs
node test-inline-dependencies.mjs
node scripts/test-ops-artifact.mjs
node test-ops-dashboard.mjs
node test-transfer-index-256.mjs
