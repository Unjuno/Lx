#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
test -f dist/server/cpython-core.wasm
test -f fixtures/site-wasi/python315-metered.wasm
test -f .openai/hosting.json
sed '/^args=/,$d' scripts/build.sh | bash
node scripts/pack-legacy-binaries.mjs dist/server
node scripts/add-site-wasi.mjs
node scripts/stamp-runtime.mjs
node scripts/validate-artifact.mjs
