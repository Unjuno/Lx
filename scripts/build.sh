#!/usr/bin/env bash
set -euo pipefail
mkdir -p dist/server dist/.openai
{ printf '%s\n' 'import l1FixedModule from "./l1-fixed.wasm";' 'const l1LoadCPython=()=>import("./cpython-probe.mjs"); const l1LoadWasi=()=>import("./wasi/runner.mjs");'; cat numeric.mjs; cat l1-script.mjs; cat multipart-probe.mjs; cat runner-diagnostics.mjs; cat transfer-session.mjs; sed '1d; /^export {/d' project-bundle.mjs; tail -n +7 research-runner.mjs; tail -n +3 worker.mjs; } > dist/server/index.js
node --input-type=module -e 'import fs from "node:fs"; const bytes=Buffer.from(fs.readFileSync("fixtures/l1-fixed-wasm.hex","utf8").trim(),"hex"); new WebAssembly.Module(bytes); fs.writeFileSync("dist/server/l1-fixed.wasm",bytes);'
cp .openai/hosting.json dist/.openai/hosting.json

args=("${L1_PYODIDE_PACKAGE:?Provide the verified Pyodide 314.0.8 npm package directory}" dist/server)
if [[ -n "${L1_NUMPY_WHEEL:-}" ]]; then args+=("$L1_NUMPY_WHEEL"); fi
python3 scripts/build-site-cpython.py "${args[@]}"
node scripts/pack-legacy-binaries.mjs dist/server
node scripts/add-site-wasi.mjs

node scripts/stamp-runtime.mjs
