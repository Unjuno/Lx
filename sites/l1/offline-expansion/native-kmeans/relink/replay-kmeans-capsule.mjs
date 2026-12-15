// Local predecessor test only, using its archived read-only project snapshot.
import assert from "node:assert/strict";
import {readFileSync,statSync} from "node:fs";
import {createHash} from "node:crypto";
import {join,resolve} from "node:path";
import {pathToFileURL} from "node:url";
import {gunzipSync} from "node:zlib";

const [root, sourcePath, candidatePath, candidateSha] = process.argv.slice(2);
assert.ok(root && sourcePath && candidatePath && /^[0-9a-f]{64}$/.test(candidateSha) && process.argv.length===6);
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
const stdlibGz=read("research-integrated.zip.gz",16817348);
assert.equal(sha(stdlibGz),"f6242f10e55055bb12d99aaf4e162f89f6b88509e98f0d1680ef64f1f97c0720");
const stdlib=gunzipSync(stdlibGz,{maxOutputLength:17059767});
assert.equal(stdlib.length,17059767);
assert.equal(sha(runtime),"a457750026b2f1e8cad2ab8f707895e7ea2d267415ec9066a1b9dea940a1bb83");
assert.equal(sha(stdlib),"b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1");
assert.ok(statSync(candidatePath).size>0 && statSync(candidatePath).size<=64*2**20);
const wasm=readFileSync(candidatePath);
assert.equal(sha(wasm),candidateSha);
assert.ok(statSync(sourcePath).size>0 && statSync(sourcePath).size<=16*2**10);
const source=readFileSync(sourcePath);
assert.equal(sha(source),"428a84bf6818417d5ac22ea3460f8c45e61a58c8ea6c35b64f67abe1d6c60b16");
const {createWasiRunner}=await import(pathToFileURL(resolve(root,"site-wasi-runtime.mjs")));
const emptyPlotAssets={matplotlibrc:[0,0]};
for(let i=0;i<203;i++)emptyPlotAssets["unused"+i]=[0,0];
const run=createWasiRunner(await WebAssembly.compile(wasm),stdlib,new Uint8Array(),emptyPlotAssets);
const fuel=650_000_000;
const observed=run(source.toString("utf8"),{fuel});
const record={
 scope:"isolated metered local candidate, archived boot ZIP, native capsule only; no estimator / production",
 candidate_wasm_sha256:sha(wasm), candidate_wasm_bytes:wasm.length, boot_zip_sha256:sha(stdlib),
 source_sha256:sha(source), exit_code:observed.exit_code, term:observed.termination, fuel_used:observed.fuel_used,
 fuel_limit:fuel, stdout_bytes:Buffer.byteLength(observed.stdout), stderr_bytes:Buffer.byteLength(observed.stderr),
 stdout:observed.stdout, stderr:observed.stderr, stdout_sha256:sha(observed.stdout),
};
console.log(JSON.stringify(record,null,2));
assert.equal(observed.exit_code,0);
assert.equal(observed.termination,null);
assert.equal(observed.stderr,"");
assert.ok(observed.fuel_used>0 && observed.fuel_used<=fuel);
const p=JSON.parse(observed.stdout);
assert.equal(p.registry_count,138);
assert.equal(p.baseline_preserved,133);
assert.equal(p.kmeans_fit_run,false);
assert.deepEqual(p.gemm,{f:[[19,22],[43,50]],d:[[19,22],[43,50]]});
