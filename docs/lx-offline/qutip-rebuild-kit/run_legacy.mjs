import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {closeSync,existsSync,fsyncSync,openSync,readFileSync,writeFileSync} from 'node:fs';
import {basename,dirname,resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

// Offline LX loader, same sandbox and fuel as the donor; no Sites operation.
const [, , runtime, donor, job, fixture, mode] = process.argv;
assert.ok(runtime && donor && job && fixture && ['--inspect','--fresh-guest'].includes(mode));
const h=(b)=>createHash('sha256').update(b).digest('hex');
const pin=(p,sha)=>{const b=readFileSync(p);assert.equal(h(b),sha,basename(p));return b};
const receipt=(n,v)=>{
  const path=resolve(job,n),fd=openSync(path,'wx',0o600);
  try {writeFileSync(fd,JSON.stringify(v)+'\n');fsyncSync(fd)}
  finally {closeSync(fd)}
  const d=openSync(dirname(path),'r');try {fsyncSync(d)} finally {closeSync(d)}
};
const loader='4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5';
pin(resolve(runtime,'site-wasi-runtime.mjs'),loader);
const shims={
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
for(const [n,d] of Object.entries(shims)) pin(resolve(runtime,n),d);
const old=new WebAssembly.Module(pin(donor,'fc6351db24627f44399f1565612c1ee4438c9241468026a4c73372dfb347a096'));
const link=JSON.parse(readFileSync(resolve(job,'link-terminal.json')));
assert.ok(link.stop_observed&&!link.guest_executed);
assert.equal(link.status,'linked_metered_static');
assert.equal(link.memory_max_mib,96);
assert.equal(link.imports,42);
assert.equal(h(readFileSync(resolve(job,'plan.json'))),link.plan_sha256);
const mod=new WebAssembly.Module(pin(resolve(job,'python315-metered.wasm'),link.wasm_sha256));
const lib=pin(resolve(job,'python315.zip'),link.zip_sha256);
const code=pin(fixture,'ed71474f30003573431c8decf466ae2d88449e28683dd634e72e7e0c018bc2f7');
assert.ok(code.length<16384&&!code.includes(0));
assert.deepEqual(WebAssembly.Module.imports(mod),WebAssembly.Module.imports(old));
assert.deepEqual(WebAssembly.Module.exports(mod),WebAssembly.Module.exports(old));
const {createWasiRunner}=await import(pathToFileURL(resolve(runtime,'site-wasi-runtime.mjs')).href);
const noPlot=Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]);
const run=createWasiRunner(mod,lib,new Uint8Array(0),noPlot);
const id={wasm_sha256:link.wasm_sha256,zip_sha256:link.zip_sha256,
          loader_sha256:loader,fixture_sha256:h(code),fuel_cap:650000000};
if(mode==='--inspect'){
  console.log(JSON.stringify({...id,status:'admitted_only',guest_executed:false}));
} else {
  assert.ok(!existsSync(resolve(job,'guest-attempt.json'))&&!existsSync(resolve(job,'guest-terminal.json')),'never replay');
  receipt('guest-attempt.json',{...id,status:'started',stop_observed:false});
  const start=performance.now();
  let out,verified=false,error=null,value=null;
  try{
    out=run(code.toString('utf8'),{fuel:id.fuel_cap});
    assert.equal(out.exit_code,0,out.stderr||out.termination);
    assert.equal(out.termination,null);
    value=JSON.parse(out.stdout);
    assert.equal(value.scope,'original QuTiP Qobj and exact LX legacy public sesolve');
    assert.equal(value.qobj_git_blob,'a9f1e6cd40f0ccf696c4b1bfce31940f928ca4f5');
    assert.equal(value.sesolve_git_blob,'50e9f1f39ca49e7ec499d996234a95a8a5072c87');
    assert.equal(value.version,'5.2.0');
    assert.equal(value.gram_trace,24);
    assert.equal(value.method,'scipy zvode adams');
    assert.equal(value.idxint_bits,32);
    assert.equal(value.expectation.length,2);
    assert.ok(Math.abs(value.expectation[0]-1)<=1e-5 && Math.abs(value.expectation[1]+1)<=1e-5);
    assert.ok(Number.isFinite(value.grid_error)&&value.grid_error<=1e-5);
    assert.ok(Number.isFinite(value.phase_observable_error)&&value.phase_observable_error<=1e-5);
    assert.ok(Number.isFinite(value.phase_state_norm_error)&&value.phase_state_norm_error<=1e-5);
    verified=true;
  }catch(err){error=String(err).slice(0,1000)}
  const final={...id,status:verified?'public_qobj_and_legacy_sesolve_pass':'blocked',
               stop_observed:true,guest_calls:1,elapsed_ms:Math.round(performance.now()-start),
               out,error,value};
  receipt('guest-terminal.json',final);
  console.log(JSON.stringify(final));
  if(!verified) process.exitCode=1;
}
