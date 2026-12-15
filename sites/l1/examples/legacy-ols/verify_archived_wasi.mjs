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
const source = pin(new URL("./wasi_legacy_ols.py", import.meta.url),
  "4bd19797cbd2ca82a1bddaecfcdde9079055bffa6b8cfee55bd7f5b9886664b2");

// Independent BigInt normal equations, not the guest's centered covariance.
const total = xs => xs.reduce((a,b)=>a+b,0n);
const ratio = (n,d) => Number(n) / Number(d);
function exact(xs,ys) {
  const x=xs.map(BigInt), y=ys.map(BigInt), n=BigInt(x.length);
  const sx=total(x), sy=total(y), xx=total(x.map(a=>a*a));
  const xy=total(x.map((a,i)=>a*y[i]));
  const d=n*xx-sx*sx, c0=xx*sy-sx*xy, c1=n*xy-sx*sy;
  const errs=y.map((b,i)=>d*b-c0-c1*x[i]);
  assert.equal(total(errs),0n);
  assert.equal(total(errs.map((e,i)=>e*x[i])),0n);
  const sse=total(errs.map(e=>e*e)), sst=n*total(y.map(a=>a*a))-sy*sy;
  return {c0,c1,d,sse,sst,r2n:d*d*sst-sse*n,r2d:d*d*sst};
}
const n=exact([-2,0,1,4],[-3,2,3,8]);
assert.equal(n.c0*25n,29n*n.d);
assert.equal(n.c1*75n,134n*n.d);
assert.equal(n.r2n*4575n,4489n*n.r2d);
assert.equal(n.sse*75n,86n*n.d*n.d);
const l=exact([0,1,2,3,4,5],[1,3,5,7,9,11]);
const numberize = v=>({coefficients:[ratio(v.c0,v.d),ratio(v.c1,v.d)],
                       r_squared:ratio(v.r2n,v.r2d),sse:ratio(v.sse,v.d*v.d)});
const expected = {legacy:numberize(l),nonperfect:numberize(n)};
const tolerance = 1e-12;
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
const actual=JSON.parse(receipt.stdout);
assert.deepEqual(Object.keys(actual).sort(),["legacy","nonperfect","statsmodels_ran"]);
assert.equal(actual.statsmodels_ran,false);
const errors={};
for (const [name,want] of Object.entries(expected)){
  const got=actual[name];
  assert.deepEqual(Object.keys(got).sort(),["coefficients","r_squared","sse"]);
  assert.ok(Array.isArray(got.coefficients) && got.coefficients.length===2);
  const values=[...got.coefficients,got.r_squared,got.sse];
  errors[name] = values.map((x,i)=>Math.abs(x-[...want.coefficients,want.r_squared,want.sse][i]));
  assert.ok(values.every(Number.isFinite) && errors[name].every(x=>x<=tolerance));
}
assert.ok(actual.nonperfect.sse>0 && actual.nonperfect.r_squared<1);
assert.ok(Buffer.byteLength(receipt.stdout)<4000);
assert.ok(Number.isSafeInteger(receipt.fuel_used) && receipt.fuel_used>0 && receipt.fuel_used<=fuel_cap);
console.log(JSON.stringify({
  scope:"archived local real LX WASI; deterministic OLS substitute, Statsmodels not run; no Sites",
  runtime_sha256:hash(wasm), stdlib_sha256:hash(stdlib), source_sha256:hash(source),
  stdout_sha256:hash(receipt.stdout), stdout_bytes:Buffer.byteLength(receipt.stdout),
  exit_code:receipt.exit_code, termination:receipt.termination, stderr:receipt.stderr,
  guest_starts:1, elapsed_ms, fuel_cap, fuel_used:receipt.fuel_used,
  python:receipt.python_version, tolerance, independent_max_abs_error:Math.max(...Object.values(errors).flat()),
  actual, expected,
}, null, 2));
