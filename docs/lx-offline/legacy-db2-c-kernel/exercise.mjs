// This is a standalone numeric WebAssembly kernel test, not a hosted or Python wheel run.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createHash} from 'node:crypto';
const [modulePath,dataPath,...extra]=process.argv.slice(2);
assert.ok(modulePath&&dataPath&&extra.length===0);
const H=x=>createHash('sha256').update(x).digest('hex');
const bytes=fs.readFileSync(modulePath);
const raw=fs.readFileSync(dataPath);
const fixture=JSON.parse(raw);
const wasm=new WebAssembly.Module(bytes);
assert.deepEqual(WebAssembly.Module.imports(wasm),[]);
const allowed=['memory','lx_signal','lx_approx','lx_detail','lx_output','lx_analyze','lx_synthesize'];
assert.deepEqual(WebAssembly.Module.exports(wasm).map(s=>s.name).sort(),allowed.sort());
const e=new WebAssembly.Instance(wasm,{}).exports;
assert.equal(e.memory.buffer.byteLength,2*65536);
const view=(ptr,n)=>new Float64Array(e.memory.buffer,ptr(),n);
for(const bad of [0,1,5,7,33,128]) {
 assert.equal(e.lx_analyze(bad),-1);
 assert.equal(e.lx_synthesize(bad),-1);
}
const started=performance.now();
const rows=[];
for (const test of fixture.cases) {
 const n=test.values.length;
 assert.ok([4,8,16,32].includes(n));
 assert.ok(test.values.every(x=>typeof x==='number'&&Number.isFinite(x)&&Math.abs(x)<=1e6));
 const levels=Math.floor(Math.log2(Math.floor(n/3)));
 const details=[];
 let x=test.values.slice();
 for(let l=0;l<levels;l++){
  view(e.lx_signal,x.length).set(x);
  assert.equal(e.lx_analyze(x.length),0);
  details.push([...view(e.lx_detail,x.length/2)]);
  x=[...view(e.lx_approx,x.length/2)];
 }
 const coefficients=[x,...details.reverse()];
 for(const d of coefficients.slice(1)){
  assert.equal(x.length,d.length);
  view(e.lx_approx,x.length).set(x);
  view(e.lx_detail,d.length).set(d);
  assert.equal(e.lx_synthesize(2*d.length),0);
  x=[...view(e.lx_output,2*d.length)];
 }
 assert.ok([...coefficients.flat(),...x].every(Number.isFinite));
 rows.push({id:test.id,levels,coefficients,reconstruction:x});
}
console.log(JSON.stringify({
  scope:'genuine selected PyWavelets 1.8.0 C kernels, standalone compiled wasm32 module; no Python bindings, no WASI host calls, not deployed',
  algorithm:'pywavelets-v1.8.0-c-kernels-db2-periodization',
  module_sha256:H(bytes),module_bytes:bytes.length,input_sha256:H(raw),cases:rows,
  instances:1,invalid_width_checks:12,guest_memory_bytes:e.memory.buffer.byteLength,
  elapsed_ms:performance.now()-started,utc:new Date().toISOString(),
}));
