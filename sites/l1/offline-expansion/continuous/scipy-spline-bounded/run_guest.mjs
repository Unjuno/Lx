// One local-only pass, using the same archived sparse profile as profile-handoff.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {existsSync, readFileSync, writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';

import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const [, , r, a, journal, fresh, authorize] = process.argv;
assert.ok(fresh && authorize === "--explicit-run");
assert.ok(r && a && journal);
const runtime=resolve(r), archived=resolve(a), stage=fileURLToPath(new URL('.',import.meta.url));
const local=f=>resolve(stage,f);
const hash=x=>createHash('sha256').update(x).digest('hex');
const pin=(path,sha)=>{
  const bytes=readFileSync(path);
  assert.equal(hash(bytes),sha,path);
  return bytes;
};
const loader=resolve(runtime,'site-wasi-runtime.mjs');
const policy='4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5';
pin(loader,policy);
const shim={
  'shim/dist/debug.js':'a91848ee180529e2a60c05dfb9584cad19cd4e1c6f391fdb76a938bcae4c0328',
  'shim/dist/fd.js':'9e82e1fc1bfd3e3573f64349dc42b4b624ed61d24e5c553f2bb4d041444f166c',
  'shim/dist/fs_mem.js':'85dbc9e0ee784d9ff8b55452644e00bf7058e32355aab974f8b71d7d85772324',
  'shim/dist/fs_opfs.js':'4b96aaeb5ac5986cf802cbf22b975c656682d22a38248160c96fc2ded5644869',
  'shim/dist/index.js':'7e2fd52ee3f728bb0b1d6e449724e0f13e3d586bb25bde6e02a66366175b5605',
  'shim/dist/strace.js':'ece435d3784d928d02bff4d015b7cb686f8c06de8536ff9f8ebc38a8f403a3be',
  'shim/dist/wasi.js':'168eb977a826f75ab0c39f9322f78cc58dbd5b233019ad1d6a7e940af8a7c4aa',
  'shim/dist/wasi_defs.js':'0db0f42ba330749a7b05095ea1fd0ff63fd2b30e84cead30fe4c28359d15f194',
  'shim/package.json':'4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c'
};
for(const [f,sha] of Object.entries(shim)) pin(resolve(runtime,f),sha);

const binary=pin(resolve(archived,'profile.metered.wasm'),'7ffd237b1f92c716c8e07a105c696747cf98e1a3870161f4444b63d27af07393');
const lib=pin(resolve(archived,'interpolate-bounded.zip'),'0ec994eb2c0e35819c0558d6368dffedd4283dcaa8d8dd3d82e907072df1e153');
const source=pin(local('spline_scalar.py'),'b53083c3a8bb2b8d1bc63efe75f36eeae271098859f2fc89711aa6e51d47cedd');
assert.ok(source.length<=16384 && !source.includes(0));
function leb(b,start){
  let i=start,n=0;
  for(let multiplier=1;multiplier<=268435456;multiplier*=128){
    assert.ok(i<b.length);
    const d=b[i++];
    n+=(d&127)*multiplier;
    if(d<128){ assert.ok(n<=0xffffffff);return [n,i]; }
  }
  throw Error('bad wasm integer');
}
let mem=null; const used=new Set();
for(let at=8;at<binary.length;){
  const id=binary[at++];
  const [n,start]=leb(binary,at);
  assert.ok(start+n<=binary.length);
  if(id){ assert.ok(!used.has(id));used.add(id); }
  if(id===5) mem=binary.subarray(start,start+n);
  at=start+n;
}
assert.equal(used.has(8),false);
assert.deepEqual(mem,Buffer.from([1,1,0x80,5,0x80,12]));
const mod=new WebAssembly.Module(binary);
const baseline=pin(resolve(journal,'l1-scipy-special-sizeopt-abi.metered.wasm'),'bb878c60818deec9fc1fccbba1879b1a72ace341633ad28131740086095d2066');
const original=new WebAssembly.Module(baseline);
const expectedImports=WebAssembly.Module.imports(original);
assert.equal(expectedImports.length,42);
assert.deepEqual(WebAssembly.Module.imports(mod),expectedImports);
assert.deepEqual(WebAssembly.Module.exports(mod),WebAssembly.Module.exports(original));
const terminal=JSON.parse(pin(resolve(archived,'terminal.json'),'51d0dd307f736fa5c55d7a1bea6f0eb4a7cfb60e921d3e60686248b4cfbfb72b'));
assert.equal(terminal.registration_count,51);
assert.ok(terminal.actual_qualified_name_markers.every(x=>binary.includes(Buffer.from(x+'\0'))));
const {createWasiRunner}=await import(pathToFileURL(loader).href);
const noPlot=Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]);
const run=createWasiRunner(mod,lib,new Uint8Array(0),noPlot);
const attempt=resolve(fresh,"attempt.json"), outPath=resolve(fresh,"terminal.json");
assert.ok(!existsSync(attempt)&&!existsSync(outPath),"no replay");
const identity={scope:"offline spline-only SciPy and bounded minimization; not QuTiP",wasm_sha256:hash(binary),zip_sha256:hash(lib),fixture_sha256:hash(source),loader_sha256:policy,memory_max_mib:96,fuel_cap:520000000};
writeFileSync(attempt,JSON.stringify({...identity,invocation_pending_or_started:true})+"\n",{flag:"wx",mode:0o600});
const at=performance.now();
const result=run(source.toString("utf8"),{fuel:identity.fuel_cap});
const elapsed=Math.round(performance.now()-at);
let data=null, error=null;
try {
 data=JSON.parse(result.stdout);
 assert.deepEqual(Object.keys(data).sort(),["bounded","spline"]);
 assert.equal(data.spline.checks,27);
 assert.equal(data.spline.max_error_by_derivative.length,3);
 assert.ok(data.spline.max_error_by_derivative.every(e=>Number.isFinite(e)&&e>=0&&e<=2e-12));
 const b=data.bounded;
 assert.equal(b.capped_status,1);assert.equal(b.nan_status,2);assert.equal(b.invalid_bounds,3);
 assert.ok(Number.isInteger(b.convergence_calls)&&b.convergence_calls>=1);
 assert.ok(Math.abs(b.interior-1.125)<1e-7&&b.endpoint>=2&&b.endpoint-2<1e-6);
} catch(e) { error=String(e).slice(0,500) }
const verified=error===null&&result.exit_code===0&&result.termination===null&&result.stderr===""&&Number.isInteger(result.fuel_used)&&result.fuel_used>0&&result.fuel_used<=identity.fuel_cap;
const record={...identity,verified,guest_calls:1,stop_observed:true,elapsed_ms:elapsed,oracle_error:error,stdout_sha256:hash(result.stdout),...result};
writeFileSync(outPath,JSON.stringify(record)+"\n",{flag:"wx",mode:0o600});
console.log(JSON.stringify(record));
if (!verified) process.exitCode=1;
