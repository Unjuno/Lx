// One brand-new, offline, metered LX interpolation computation.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync, existsSync, writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const [, , runtimeDir, staticRoot, workDir, meterSHA, gateSHA] = process.argv;
assert.ok(runtimeDir && staticRoot && workDir && /^[a-f0-9]{64}$/.test(meterSHA) && /^[a-f0-9]{64}$/.test(gateSHA));
const sum = x => createHash('sha256').update(x).digest('hex');
const pin = (path,digest) => {
  const data=readFileSync(path); assert.equal(sum(data),digest,path); return data;
};
const runtime=resolve(runtimeDir);
const out=resolve(workDir);
const loader=resolve(runtime,'site-wasi-runtime.mjs');
pin(loader,'4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5');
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
const gate=JSON.parse(pin(resolve(out,'metered-static.json'),gateSHA));
assert.equal(gate.static_gate,'PASS_NO_GUEST');
assert.equal(gate.metered_sha256,meterSHA);
assert.equal(gate.program_imports.fd_renumber_denied_errno,76);
assert.deepEqual(gate.memory_pages,[640,1536]);
assert.equal(gate.autostart,false);
assert.equal(gate.fuel_global_mutable_i32,true);
assert.equal(gate.max_fuel,650000000);
const wasm=pin(resolve(out,'metered','candidate.metered.wasm'),meterSHA);
assert.equal(wasm.length,gate.metered_bytes);
const zip=pin(resolve(staticRoot,'static-closure-v5','candidate-stdlib.zip'),gate.zip_sha256);
const src=pin(resolve(out,'verify_narrow_interp_guest.py'),gate.source_sha256);
assert.equal(gate.source_sha256,'9cc2d650383cbd7c649461195fd8a66c0f008460d7b926e258e115b34a627bad');
assert.ok(src.length<=16384 && !src.includes(0));
const start=resolve(out,'guest-attempt-once.json');
assert.equal(existsSync(start),false,'attempt already issued; do not replay');
const mod=new WebAssembly.Module(wasm);
const imps=WebAssembly.Module.imports(mod);
assert.ok(imps.every(x=>x.module==='wasi_snapshot_preview1' && x.kind==='function'));
assert.deepEqual(imps.filter(x=>x.name==='fd_renumber').length,1);
assert.equal(imps.length,gate.program_imports.count);
assert.deepEqual(WebAssembly.Module.exports(mod).map(x=>[x.name,x.kind]),
                 [['memory','memory'],['_start','function'],['__l1_remaining','global']]);
const {createWasiRunner}=await import(pathToFileURL(loader).href);
const noPlot=Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]);
const run=createWasiRunner(mod,zip,new Uint8Array(0),noPlot);
const fuel=650000000;
const identity={guest_scope:'archived_LX_metered_SciPy_real_interp1d_new_synthetic_input',metered_sha256:meterSHA,
                zip_sha256:gate.zip_sha256,source_sha256:gate.source_sha256,static_sha256:gateSHA,
                previous_runs_replayed:0,guest_slots_reserved:1,fuel_cap:fuel,memory_max_mib:96,
                denied_fd_renumber_errno:76,plot_api_exercised:false};
writeFileSync(start,JSON.stringify({...identity,stage:'guest_invocation_pending_or_started'})+'\n',{flag:'wx',mode:0o600});
const t=performance.now();
const result=run(src.toString('utf8'),{fuel});
const expected='{"boundary_rejects":2,"fills":[-13.0,4.0,12.0,17.0],"values":[12.0,4.0,2.0,4.0,9.0,11.0,0.0,8.0],"version":"1.18.1"}\n';
const verified=result.exit_code===0 && result.termination===null && result.stderr==='' &&
               result.stdout===expected && Number.isInteger(result.fuel_used) && result.fuel_used>0 && result.fuel_used<=fuel;
const terminal={...identity,guest_calls:1,stop_observed:true,elapsed_ms:Math.round(performance.now()-t),
                stdout_bytes:Buffer.byteLength(result.stdout),stdout_sha256:sum(result.stdout),
                expected_stdout_sha256:sum(expected),stderr_bytes:Buffer.byteLength(result.stderr),
                verified,...result};
writeFileSync(resolve(out,'guest-terminal.json'),JSON.stringify(terminal)+'\n',{flag:'wx',mode:0o600});
console.log(JSON.stringify(terminal));
if(!verified) process.exitCode=1;

