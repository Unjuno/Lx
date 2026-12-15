// Independent, one-guest verification of the fixed legacy calculation.
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
import {resolve} from "node:path";
import {pathToFileURL} from "node:url";
import {gunzipSync} from "node:zlib";
import {performance} from "node:perf_hooks";

const [, , archivedCheckout] = process.argv;
if (!archivedCheckout) throw Error("usage: node verify_archived_wasi.mjs ARCHIVED_CHECKOUT");
const root = resolve(archivedCheckout);
const runtime = resolve(root, "dist/server/wasi");
const hash = data => createHash("sha256").update(data).digest("hex");
function pin(file, expected) {
  const data = readFileSync(file);
  assert.equal(hash(data), expected, "pinned input mismatch");
  return data;
}
const pins = {
  "site-wasi-runtime.mjs": "a457750026b2f1e8cad2ab8f707895e7ea2d267415ec9066a1b9dea940a1bb83",
  "python315-metered.wasm": "03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652",
  "shim/dist/debug.js": "a91848ee180529e2a60c05dfb9584cad19cd4e1c6f391fdb76a938bcae4c0328",
  "shim/dist/fd.js": "9e82e1fc1bfd3e3573f64349dc42b4b624ed61d24e5c553f2bb4d041444f166c",
  "shim/dist/fs_mem.js": "85dbc9e0ee784d9ff8b55452644e00bf7058e32355aab974f8b71d7d85772324",
  "shim/dist/fs_opfs.js": "4b96aaeb5ac5986cf802cbf22b975c656682d22a38248160c96fc2ded5644869",
  "shim/dist/index.js": "7e2fd52ee3f728bb0b1d6e449724e0f13e3d586bb25bde6e02a66366175b5605",
  "shim/dist/strace.js": "ece435d3784d928d02bff4d015b7cb686f8c06de8536ff9f8ebc38a8f403a3be",
  "shim/dist/wasi.js": "168eb977a826f75ab0c39f9322f78cc58dbd5b233019ad1d6a7e940af8a7c4aa",
  "shim/dist/wasi_defs.js": "0db0f42ba330749a7b05095ea1fd0ff63fd2b30e84cead30fe4c28359d15f194",
  "shim/package.json": "4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c",
};
let wasm;
for (const [name, sha] of Object.entries(pins)) {
  const data = pin(resolve(runtime, name), sha);
  if (name.endsWith(".wasm")) wasm = data;
}
const zipped = pin(resolve(root, "fixtures/site-wasi/research-integrated.zip.gz"),
  "f6242f10e55055bb12d99aaf4e162f89f6b88509e98f0d1680ef64f1f97c0720");
const stdlib = gunzipSync(zipped, {maxOutputLength: 64*1024*1024});
assert.equal(hash(stdlib), "b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1");
const source = pin(new URL("./wasi_legacy_chunk_sum.py", import.meta.url),
  "e461e5cd219b422e7d1452a9e17a1b76640032374f9b8bc510ddcadcc73492a4");

// Different implementation: sum of the interval via half the endpoints,
// not iterating source integers or borrowing a host/guest output golden.
const receipts = [];
for (let start=0, id=0; start<100000; start+=8192, id++) {
  const stop=Math.min(100000,start+8192), count=stop-start;
  receipts.unshift({count,id,start,stop,sum:count*(start+stop-1)/2});
}
assert.equal(receipts.reduce((t,r)=>t+r.count,0),100000);
assert.equal(receipts.reduce((t,r)=>t+r.sum,0),4999950000);
const expected = {
  dask_ran: false, receipts,
  rejected: ["missing_chunk","duplicate_chunk","invalid_chunk"],
  summary: {chunks:13,records:100000,sum:4999950000},
};
const expectedStdout = JSON.stringify(expected)+"\n";

const {createWasiRunner} = await import(pathToFileURL(resolve(runtime, "site-wasi-runtime.mjs")).href);
const unusedPlot = Object.fromEntries([["matplotlibrc",[0,0]],
  ...Array.from({length:203},(_,i)=>["unused"+i,[0,0]])]);
const run = createWasiRunner(new WebAssembly.Module(wasm), stdlib, new Uint8Array(0), unusedPlot);
const fuel_cap = 130000000;
const t0 = performance.now();
const receipt = run(source.toString("utf8"), {fuel: fuel_cap});
const elapsed_ms = Math.round(performance.now()-t0);
assert.equal(receipt.exit_code, 0, JSON.stringify(receipt));
assert.equal(receipt.termination, null);
assert.equal(receipt.stderr, "");
assert.equal(receipt.python_version,"3.15.2");
assert.equal(receipt.stdout,expectedStdout);
assert.ok(Number.isSafeInteger(receipt.fuel_used) && receipt.fuel_used>0 && receipt.fuel_used<=fuel_cap);
console.log(JSON.stringify({
  scope:"archived local real LX WASI; deterministic substitute, Dask not run; no Sites",
  runtime_sha256:hash(wasm), stdlib_sha256:hash(stdlib), source_sha256:hash(source),
  stdout_sha256:hash(receipt.stdout), stdout_bytes:Buffer.byteLength(receipt.stdout),
  exit_code:receipt.exit_code, termination:receipt.termination, stderr:receipt.stderr,
  guest_starts:1, elapsed_ms, fuel_cap, fuel_used:receipt.fuel_used,
  python:receipt.python_version, ...expected,
}, null, 2));
