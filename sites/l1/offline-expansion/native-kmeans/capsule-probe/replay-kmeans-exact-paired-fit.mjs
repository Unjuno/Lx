// Local WASI gate: accept only the exact paired v59 Python archive.
import assert from "node:assert/strict";
import {readFileSync,statSync} from "node:fs";
import {createHash} from "node:crypto";
import {join,resolve} from "node:path";
import {pathToFileURL} from "node:url";
import {gunzipSync} from "node:zlib";

const [root, sourcePath, candidatePath, pythonZipPath] = process.argv.slice(2);
assert.ok(root && sourcePath && candidatePath && pythonZipPath && process.argv.length===6);
const sha = bytes => createHash("sha256").update(bytes).digest("hex");
const read = (file,max) => {
  const full=join(root,file);
  assert.ok(statSync(full).size>0 && statSync(full).size<=max);
  return readFileSync(full);
};
const runtime = read("site-wasi-runtime.mjs",64*1024);
const pins = {
  "index.js":"7e2fd52ee3f728bb0b1d6e449724e0f13e3d586bb25bde6e02a66366175b5605",
  "wasi.js":"168eb977a826f75ab0c39f9322f78cc58dbd5b233019ad1d6a7e940af8a7c4aa",
  "wasi_defs.js":"0db0f42ba330749a7b05095ea1fd0ff63fd2b30e84cead30fe4c28359d15f194",
  "fd.js":"9e82e1fc1bfd3e3573f64349dc42b4b624ed61d24e5c553f2bb4d041444f166c",
  "fs_mem.js":"85dbc9e0ee784d9ff8b55452644e00bf7058e32355aab974f8b71d7d85772324",
  "fs_opfs.js":"4b96aaeb5ac5986cf802cbf22b975c656682d22a38248160c96fc2ded5644869",
  "debug.js":"a91848ee180529e2a60c05dfb9584cad19cd4e1c6f391fdb76a938bcae4c0328",
  "strace.js":"ece435d3784d928d02bff4d015b7cb686f8c06de8536ff9f8ebc38a8f403a3be",
};
for(const [name,digest] of Object.entries(pins)){
  assert.equal(sha(read("shim/dist/"+name,256*1024)),digest,name);
}
const expectedZipSha="7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3";
const expectedWasmSha="0dbcff23143643751e658dc87a10aa9f998667e7c7644a226de20903072a0819";
assert.equal(statSync(pythonZipPath).size,33388683,"wrong paired ZIP length");
const stdlib=readFileSync(pythonZipPath);
assert.equal(sha(stdlib),expectedZipSha,"wrong paired ZIP SHA-256");
assert.equal(sha(runtime),"a457750026b2f1e8cad2ab8f707895e7ea2d267415ec9066a1b9dea940a1bb83");
assert.equal(statSync(candidatePath).size,57189096);
const wasm=readFileSync(candidatePath);
assert.equal(sha(wasm),expectedWasmSha,"wrong metered candidate SHA-256");
assert.equal(statSync(sourcePath).size,1804);
const source=readFileSync(sourcePath);
assert.equal(sha(source),"dd7e9456ab6d5826edd626141814f01d6f00ee0c5f997ad983a4258206b4b0cd","wrong legacy fixture SHA-256");
const {createWasiRunner}=await import(pathToFileURL(resolve(root,"site-wasi-runtime.mjs")));
const unusedPlotAssets={matplotlibrc:[0,0]};
for(let i=0;i<203;i++)unusedPlotAssets["unused"+i]=[0,0];
const run=createWasiRunner(await WebAssembly.compile(wasm),stdlib,new Uint8Array(),unusedPlotAssets);
const fuel=650_000_000;
const observed=run(source.toString("utf8"),{fuel});
const record={
  scope:"one exact legacy KMeans fit on isolated metered candidate with paired v59 runtime ZIP; no hosted action",
  candidate_wasm_sha256:expectedWasmSha, python_zip_sha256:expectedZipSha, python_zip_bytes:stdlib.length,
  source_sha256:sha(source),exit_code:observed.exit_code,termination:observed.termination,fuel_used:observed.fuel_used,
  fuel_limit:fuel,memory_max_bytes:100663296,stdout_bytes:Buffer.byteLength(observed.stdout),
  stderr_bytes:Buffer.byteLength(observed.stderr),stdout:observed.stdout,stderr:observed.stderr,
  stdout_sha256:sha(observed.stdout),
};
console.log(JSON.stringify(record,null,2));
assert.equal(observed.exit_code,0);
assert.equal(observed.termination,null);
assert.equal(observed.stderr,"");
assert.ok(observed.fuel_used>0 && observed.fuel_used<=fuel);
const p=JSON.parse(observed.stdout);
assert.equal(p.platform,"wasi");
assert.equal(p.estimator,"sklearn.cluster.KMeans");
assert.equal(p.estimator_module,"sklearn.cluster._kmeans");
assert.equal(p.sklearn,"1.9.1");
assert.equal(p.scikit_learn_distribution,"1.9.1");
assert.equal(p.lloyd_kernel,"built-in");
assert.equal(p.random_state,3);
assert.deepEqual(p.centers,[[0,0.5],[10,10.5]]);
assert.deepEqual(p.labels,[0,0,1,1]);
assert.equal(p.inertia,1);
