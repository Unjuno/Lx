// One local metered guest, not a live Site. A missing terminal is never a retry license.
import {readFileSync, writeFileSync, existsSync} from "node:fs";
import {resolve, join} from "node:path";
import {fileURLToPath, pathToFileURL} from "node:url";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";

const home = fileURLToPath(new URL(".", import.meta.url));
const sha = buf => createHash("sha256").update(buf).digest("hex");
const local = name => readFileSync(join(home, name), "utf8");
const [archive, folder] = process.argv.slice(2);
assert(archive && folder, "node run.mjs ARCHIVED_PROFILE EMPTY_OUTPUT_DIRECTORY");
const profile = JSON.parse(local("profile.json"));
for (const [file, digest] of Object.entries(profile)) {
  assert.equal(sha(readFileSync(join(archive, file))), digest, file);
}
const inputs = ["lx_trees.py", "tree_shap.py"].map(name => ({name, content:local(name)}));
for (const name of ["xgb-legacy", "xgb-interaction", "lgb-legacy", "lgb-interaction"]) {
  const {kind, model, rows} = JSON.parse(local(name + ".json"));
  inputs.push({name:name + ".json", content:JSON.stringify({kind, model, rows})});
}
const code = '"""' + local("SHAP-LICENSE") + '"""\n' + local("guest.py");
assert(Buffer.byteLength(code) <= 16384);
assert(inputs.length <= 6 && inputs.every(f => Buffer.byteLength(f.content) <= 8192));
const fuel = 650_000_000;
const attempt = {
  scope:"archived-local-wasi", profile_sha256:sha(local("profile.json")),
  code_sha256:sha(code), fuel,
  workspace:inputs.map(({name, content}) => ({name, bytes:Buffer.byteLength(content), sha256:sha(content)})),
};
const {createWasiRunner} = await import(pathToFileURL(resolve(archive,"shim-candidate/runtime.mjs")));
const wasm = await WebAssembly.compile(readFileSync(join(archive,"l1-numpy-metered.wasm")));
const run = createWasiRunner(wasm, new Uint8Array(readFileSync(join(archive,"python315-l1.zip"))));
const save = (name, data) => writeFileSync(join(folder,name), JSON.stringify(data,null,2)+"\n",{flag:"wx"});
assert(!existsSync(join(folder,"terminal.json")), "existing terminal");
save("attempt.json", attempt);
const begin = performance.now();
const result = run(code, {fuel, workspaceFiles:inputs});
const wall_ms = +(performance.now()-begin).toFixed(3);
const terminal = {
  attempt_sha256:sha(readFileSync(join(folder,"attempt.json"))), node:process.version, wall_ms,
  ...result, stdout_sha256:sha(result.stdout), stdout_bytes:Buffer.byteLength(result.stdout),
};
save("terminal.json", terminal);
console.log(JSON.stringify(terminal));
if (result.exit_code !== 0 || result.stderr || result.termination) process.exitCode = 1;
