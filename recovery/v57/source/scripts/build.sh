#!/usr/bin/env bash
set -euo pipefail
bash scripts/build-worker.sh

args=("${L1_PYODIDE_PACKAGE:?Provide the verified Pyodide 314.0.8 npm package directory}" dist/server)
if [[ -n "${L1_NUMPY_WHEEL:-}" ]]; then args+=("$L1_NUMPY_WHEEL"); fi
python3 scripts/build-site-cpython.py "${args[@]}"
node scripts/pack-legacy-binaries.mjs dist/server
node scripts/add-site-wasi.mjs
node scripts/move-legacy-data.mjs dist/server

node scripts/stamp-runtime.mjs
