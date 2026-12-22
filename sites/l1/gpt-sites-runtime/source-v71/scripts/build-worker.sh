#!/usr/bin/env bash
set -euo pipefail
mkdir -p dist/server/vendor/stablelib dist/.openai
cp vendor/stablelib/*.mjs vendor/stablelib/LICENSE dist/server/vendor/stablelib/
{ printf '%s\n' 'import l1FixedModule from "./l1-fixed.wasm";' 'const l1LoadCPython=()=>import("./cpython-probe.mjs"); const l1LoadWasi=()=>import("./wasi/runner.mjs"); const l1LoadWasiArchiveSpec=async()=> (await import("./wasi/archive-spec.mjs")).archiveSpec;'; cat numeric.mjs; cat l1-script.mjs; cat multipart-probe.mjs; cat runner-diagnostics.mjs; cat transfer-session.mjs; sed '1d; /^export {/d' project-bundle.mjs; cat ops-dashboard.mjs; node scripts/pack-ops-dashboard.mjs; tail -n +7 research-runner.mjs | sed '/^export {l1TransferRawPut} from /d'; tail -n +3 worker.mjs; } > dist/server/index.js
node --input-type=module -e 'import fs from "node:fs"; const bytes=Buffer.from(fs.readFileSync("fixtures/l1-fixed-wasm.hex","utf8").trim(),"hex"); new WebAssembly.Module(bytes); fs.writeFileSync("dist/server/l1-fixed.wasm",bytes);'
cp .openai/hosting.json dist/.openai/hosting.json
