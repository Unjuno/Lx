import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { createHash } from "node:crypto";
import assert from "node:assert/strict";
const [archive, file, profileFile] = process.argv.slice(2);
const sha = b => createHash("sha256").update(b).digest("hex");
const wasmSha = "a959dcd46a8967f2f4d1e8a7dd403a667353c19802cf58d175dbe68f27205b9a";
const profileSha = "7dd629a1892c3f2a811d850456a1aafea8dcf0b1987aabd9d76e994c079a208a";
const payload = readFileSync(file);
assert.equal(sha(payload), wasmSha);
assert.equal(payload.length, 321772);
assert.equal(sha(readFileSync(process.execPath)), "564f3d4289b0ce68b048c6ec3555e7b37154ff4419409c7f1319ab211609d9cd");
assert.equal(process.version, "v24.24.0");
const pinsBytes = readFileSync(profileFile);
assert.equal(sha(pinsBytes), profileSha);
const pins = JSON.parse(pinsBytes);
for (const [name, digest] of Object.entries(pins).filter(([x]) => x.startsWith("shim-candidate/"))) {
  assert.equal(sha(readFileSync(resolve(archive,name))), digest, name);
}
const loader = resolve(archive, "shim-candidate/runtime.mjs");
const loaderSource = readFileSync(loader, "utf8");
const inspect = {artifact_sha256:wasmSha, bytes:payload.length, profile_sha256:profileSha, node:process.version,
  node_binary_sha256:sha(readFileSync(process.execPath)), loader_sha256:sha(loaderSource),
  format_valid:WebAssembly.validate(payload), compile:null, policy_import_check:null, exports:null,
  instantiate_called:false, wasi_start_called:false, guest_started:false};
let module;
try {
  module = await WebAssembly.compile(payload);
  inspect.compile = "PASS";
} catch (error) {
  inspect.compile = "REFUSED";
  inspect.error = {name:error.name,message:error.message};
}
if (module) {
  inspect.imports = WebAssembly.Module.imports(module);
  inspect.exports = WebAssembly.Module.exports(module);
  const {createWasiRunner} = await import(pathToFileURL(loader));
  try {
    const runner = createWasiRunner(module, new Uint8Array(0));
    assert.equal(typeof runner, "function");
    inspect.policy_import_check = "PASS";
  } catch (error) {
    inspect.policy_import_check = "REFUSED";
    inspect.error = {name:error.name,message:error.message};
  }
  assert.match(loaderSource, /const remaining=instance\.exports\.__l1_remaining;/);
  assert.match(loaderSource, /if\(!\(remaining instanceof WebAssembly\.Global\)\)throw Error\('unmetered_wasi_module'\);/);
  const meter = inspect.exports.find(x=>x.name==="__l1_remaining");
  inspect.meter_present = meter?.kind === "global";
  if (!inspect.meter_present && inspect.policy_import_check === "PASS") {
    inspect.refusal = "unmetered_wasi_module";
    inspect.refusal_basis = "original loader source and exact module export inspection; run closure not invoked";
  }
}
console.log(JSON.stringify(inspect, null, 2));
