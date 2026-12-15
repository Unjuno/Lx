// Local predecessor test only, using its archived read-only project snapshot.
import assert from "node:assert/strict";
import {readFileSync,statSync} from "node:fs";
import {createHash} from "node:crypto";
import {join,resolve} from "node:path";
import {pathToFileURL} from "node:url";
import {gunzipSync} from "node:zlib";

const [root, blobPath, wantedZip, sourcePath] = process.argv.slice(2);
assert.ok(root && blobPath && sourcePath && /^[0-9a-f]{64}$/.test(wantedZip ?? ""));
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
const wasmGz = read("python315-metered.wasm.gz",12120017);
const stdlibGz = read("research-integrated.zip.gz",16817348);
assert.equal(sha(wasmGz),"e8e3fab422755004d4a48581a0098e03686de5aeeb2a697d40f04ce53c9d9770");
assert.equal(sha(stdlibGz),"f6242f10e55055bb12d99aaf4e162f89f6b88509e98f0d1680ef64f1f97c0720");
const wasm = gunzipSync(wasmGz,{maxOutputLength:44926129});
const stdlib = gunzipSync(stdlibGz,{maxOutputLength:17059767});
assert.equal(wasm.length,44926129); assert.equal(stdlib.length,17059767);
assert.equal(sha(runtime),"a457750026b2f1e8cad2ab8f707895e7ea2d267415ec9066a1b9dea940a1bb83");
assert.equal(sha(wasm),"03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652");
assert.equal(sha(stdlib),"b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1");
assert.ok(statSync(blobPath).size>0 && statSync(blobPath).size<=256*1024);
assert.equal(statSync(sourcePath).size,2145);
const blob = readFileSync(blobPath), exactSource = readFileSync(sourcePath);
assert.equal(sha(blob),wantedZip);
assert.equal(sha(exactSource),"ac97dc575efd4cc336b7fcc434e7c012d1b295c2bde8c9b28279547741ad4f68");
// This older runner does not expose the current dependency mount. Change
// only that literal and prepend import on the documented archived mount.
const marker='FIXTURE_ARCHIVE = "/work/dependency-0.zip"';
const src = exactSource.toString("utf8");
assert.equal(src.split(marker).length,2);
const adapted = 'import sys; sys.path.insert(0, "/work/project.zip")\n' + src.replace(marker,'FIXTURE_ARCHIVE = "/work/project.zip"');
const {createWasiRunner} = await import(pathToFileURL(resolve(root,"site-wasi-runtime.mjs")));
const assets = {matplotlibrc:[0,0]};
for(let i=0;i<203;i++) assets["unused"+i]=[0,0];
const runner = createWasiRunner(await WebAssembly.compile(wasm),stdlib,new Uint8Array(),assets);
const result = runner(adapted,{fuel:350_000_000,projectFiles:[{name:"project.zip",data:blob}]});
if(result.exit_code!==0) console.error(JSON.stringify({exit_code:result.exit_code,termination:result.termination,stderr:result.stderr,fuel_used:result.fuel_used}));
assert.equal(result.exit_code,0);
assert.equal(result.stderr,"");
assert.equal(result.termination,null);
assert.equal(Buffer.byteLength(result.stdout),204);
assert.equal(sha(result.stdout),"42ff83c294451507f0e8803dd8918c1610fa82ee2d85fc162d81f7b3367b32e8");
assert.ok(result.fuel_used>0&&result.fuel_used<=350_000_000);
console.log(JSON.stringify({scope:"older local archived WASI via readonly project ZIP; no hosted run",
  canonical_source_sha256:sha(exactSource),adapted_source_sha256:sha(adapted),payload_sha256:sha(blob),
  fuel_budget:350_000_000,transitive_shim_files_verified:Object.keys(pins).length,runtime_wasm_sha256:sha(wasm),runtime_zip_sha256:sha(stdlib),stdout_bytes:Buffer.byteLength(result.stdout),
  stdout_sha256:sha(result.stdout),guest_result:result},null,2));
