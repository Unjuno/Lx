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
const source = pin(new URL("./wasi_continuous_sensitivity.py", import.meta.url),
  "5b6620fc7a7a2ec0e8d6c00d558a592c7dc5eb7e3fed878b35573254e97f4c35");

// Exact fixed-point representation of all sampled points, using the
// common denominator 2^10 * 3^6 * 5^4 * 7^4. No guest outputs enter the oracle.
const N=512n, grid=2n**10n*3n**6n*5n**4n*7n**4n;
function radical(n,b){
  let denom=b, out=0n;
  for (; n>0n; n/=b,denom*=b){assert.equal(grid%denom,0n);out+=(n%b)*(grid/denom);}
  return out;
}
const rows=[];
const model=(x,y)=>x+2n*y;
for(let i=1n;i<=N;i++){
  const a0=radical(i,2n),a1=radical(i,3n),b0=radical(i,5n),b1=radical(i,7n);
  rows.push([model(a0,a1),model(b0,a1),model(a0,b1),model(b0,b1)]);
}
assert.equal(rows.length*4,2048);
const sum=xs=>xs.reduce((a,b)=>a+b,0n);
const pool=rows.flatMap(([a,, ,b])=>[a,b]), all=sum(rows.flat());
const vab=2n*N*sum(pool.map(x=>x*x))-sum(pool)**2n;
assert.ok(vab>0n);
const ratio=(n,d)=>Number(n)/Number(d);
const oracle={first_order:[],total_order:[]};
for(const j of [1,2]){
  oracle.first_order.push(ratio(sum(rows.map(row=>(row[3]*4n*N-all)*(row[j]-row[0]))),vab));
  oracle.total_order.push(ratio(2n*N*sum(rows.map(row=>(row[j]-row[0])**2n)),vab));
}
const analytical=[0.2,0.8], tolerance=0.04;
const {createWasiRunner} = await import(pathToFileURL(resolve(runtime, "site-wasi-runtime.mjs")).href);
const unusedPlot = Object.fromEntries([["matplotlibrc",[0,0]],
  ...Array.from({length:203},(_,i)=>["unused"+i,[0,0]])]);
const run = createWasiRunner(new WebAssembly.Module(wasm), stdlib, new Uint8Array(0), unusedPlot);
const fuel_cap = 160000000;
const t0 = performance.now();
const receipt = run(source.toString("utf8"), {fuel: fuel_cap});
const elapsed_ms = Math.round(performance.now()-t0);
assert.equal(receipt.exit_code, 0, JSON.stringify(receipt));
assert.equal(receipt.termination, null);
assert.equal(receipt.stderr, "");
assert.equal(receipt.python_version,"3.15.2");
const actual=JSON.parse(receipt.stdout);
assert.equal(actual.evaluations,2048);
assert.equal(actual.sampler,"halton_2_3_5_7");
assert.equal(actual.original_sampler_ran,false);
assert.equal(actual.salib_ran,false);
let maxIndependent=0, maxAnalytic=0;
for(const key of ["first_order","total_order"]){
  assert.equal(actual[key].length,2);
  for(const [i,v] of actual[key].entries()){
    assert.ok(Number.isFinite(v));
    const d=Math.abs(v-oracle[key][i]), e=Math.abs(v-analytical[i]);
    assert.ok(d<=1e-12,"exact fixed-point comparison mismatch");
    assert.ok(e<=tolerance,"analytic legacy tolerance missed");
    maxIndependent=Math.max(maxIndependent,d);
    maxAnalytic=Math.max(maxAnalytic,e);
  }
}
assert.ok(Buffer.byteLength(receipt.stdout)<4000);
assert.ok(Number.isSafeInteger(receipt.fuel_used) && receipt.fuel_used>0 && receipt.fuel_used<=fuel_cap);
console.log(JSON.stringify({
  scope:"archived local real LX WASI; continuous workload substitute; original Sobol sampler and SALib not run; no Sites",
  runtime_sha256:hash(wasm), stdlib_sha256:hash(stdlib), source_sha256:hash(source),
  stdout_sha256:hash(receipt.stdout), stdout_bytes:Buffer.byteLength(receipt.stdout),
  exit_code:receipt.exit_code, termination:receipt.termination, stderr:receipt.stderr,
  guest_starts:1, elapsed_ms, fuel_cap, fuel_used:receipt.fuel_used,
  python:receipt.python_version, tolerance, independent_max_abs_error:maxIndependent,
  analytical_max_abs_error:maxAnalytic, actual, oracle, analytical,
}, null, 2));
