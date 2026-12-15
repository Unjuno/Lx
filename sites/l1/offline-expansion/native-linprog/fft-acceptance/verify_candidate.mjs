// Offline one-guest qualification for the historical, read-only project mount.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';

const [, , runtimeArg, stageArg, sourceArg] = process.argv;
if (!runtimeArg || !stageArg || !sourceArg)
  throw Error('usage: verify_candidate.mjs LEGACY_RUNTIME_DIR STAGING_DIR EXACT_LP_SOURCE');
const runtime = resolve(runtimeArg);
const hash = x => createHash('sha256').update(x).digest('hex');
const loader = resolve(runtime, 'site-wasi-runtime.mjs');
assert.equal(hash(readFileSync(loader)), 'a457750026b2f1e8cad2ab8f707895e7ea2d267415ec9066a1b9dea940a1bb83');
const shim = {
  'shim/dist/debug.js': 'a91848ee180529e2a60c05dfb9584cad19cd4e1c6f391fdb76a938bcae4c0328',
  'shim/dist/fd.js': '9e82e1fc1bfd3e3573f64349dc42b4b624ed61d24e5c553f2bb4d041444f166c',
  'shim/dist/fs_mem.js': '85dbc9e0ee784d9ff8b55452644e00bf7058e32355aab974f8b71d7d85772324',
  'shim/dist/fs_opfs.js': '4b96aaeb5ac5986cf802cbf22b975c656682d22a38248160c96fc2ded5644869',
  'shim/dist/index.js': '7e2fd52ee3f728bb0b1d6e449724e0f13e3d586bb25bde6e02a66366175b5605',
  'shim/dist/strace.js': 'ece435d3784d928d02bff4d015b7cb686f8c06de8536ff9f8ebc38a8f403a3be',
  'shim/dist/wasi.js': '168eb977a826f75ab0c39f9322f78cc58dbd5b233019ad1d6a7e940af8a7c4aa',
  'shim/dist/wasi_defs.js': '0db0f42ba330749a7b05095ea1fd0ff63fd2b30e84cead30fe4c28359d15f194',
  'shim/package.json': '4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c',
};
for (const [name, want] of Object.entries(shim))
  assert.equal(hash(readFileSync(resolve(runtime, name))), want, name);
const stage = resolve(stageArg), pkg = (name) => readFileSync(resolve(stage,name));
const src = readFileSync(sourceArg,'utf8');
assert.equal(hash(src),'0eb9ed06005d70de5be0b60075dd18ac760d2de6bb475d1657e8d30c00c96f50');
const archive = pkg('python-lib-candidate.zip');
const baseline = gunzipSync(readFileSync(resolve(runtime,'python315-metered.wasm.gz')),{maxOutputLength:64*1024*1024});
const wasm = pkg('metered.wasm');
const meter = pkg('meter.log').toString();
const recorded = meter.match(/^([0-9a-f]{64})  metered\.wasm$/m)?.[1];
assert.equal(hash(wasm),recorded,'metered candidate hash from successful local metering/validation');
assert.ok(wasm.length>0&&wasm.length<64*1024*1024,'candidate WASM bounded');
const counts=meter.match(/^\{'functions': (\d+), 'loop_headers': (\d+)\}$/m);
assert.ok(counts,'pinned direct meter emitted counters');
const instrumented={functions:Number(counts[1]),loop_headers:Number(counts[2])};
assert.ok(instrumented.functions>500 && instrumented.loop_headers>500);
const zipProof=JSON.parse(pkg('zip-evidence.json').toString());
assert.equal(zipProof.previous_zip_sha256,'83bf0c84bc7fcd23f26b7fc6cb35cb08490194ef91975382566252ce406d9634');
assert.equal(zipProof.unchanged_existing_entries,2670);
assert.equal(zipProof.candidate_entries,2686);
assert.equal(archive.length,zipProof.candidate_zip_bytes);
assert.ok(archive.length<=32*1024*1024);
assert.equal(hash(archive),zipProof.candidate_zip_sha256);
assert.equal(hash(baseline),'03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652');

// Check limits and absence of an automatic start section before instantiating any guest.
function binaryLimits(data){
  assert.equal(data.subarray(0,8).toString('hex'),'0061736d01000000');
  let pos=8, memory=null, autostart=false, functions=null, codeBodies=null;
  const uleb=()=>{
    let n=0;
    for(let i=0;i<5;i++){
      assert.ok(pos<data.length);
      const b=data[pos++]; n+=(b&127)*128**i;
      if(b<128){assert.ok(n<=0xffffffff);return n;}
    }
    throw Error('oversized ULEB');
  };
  while(pos<data.length){
    const id=data[pos++], length=uleb(), end=pos+length;
    assert.ok(end<=data.length);
    if(id===5){
      assert.equal(memory,null);
      assert.equal(uleb(),1,'one defined memory');
      assert.equal(uleb(),1,'only a bounded unshared memory');
      const min=uleb(), max=uleb();
      memory={min,max};
      assert.equal(pos,end);
    }
    if(id===3){assert.equal(functions,null);functions=uleb();}
    if(id===10){assert.equal(codeBodies,null);codeBodies=uleb();}
    if(id===8)autostart=true;
    pos=end;
  }
  assert.ok(functions>0 && functions===codeBodies);
  return {memory,autostart,functions};
}
const {functions:oldFunctions,...oldLimits}=binaryLimits(baseline);
const {functions:meterFunctions,...limits}=binaryLimits(wasm);
assert.equal(meterFunctions,instrumented.functions+1,'binary-defined functions include exactly the meter helper');
assert.ok(meterFunctions>oldFunctions);
assert.deepEqual(limits,{memory:{min:640,max:1536},autostart:false});
assert.deepEqual(limits,oldLimits);
const module=new WebAssembly.Module(wasm), oldModule=new WebAssembly.Module(baseline);
const entries=m=>WebAssembly.Module.imports(m).map(x=>JSON.stringify(x)).sort();
assert.deepEqual(entries(module),entries(oldModule),'no additional imports or widened permission');
const exports=m=>WebAssembly.Module.exports(m).map(x=>JSON.stringify(x)).sort();
assert.deepEqual(exports(module),exports(oldModule),'identical worker-facing ABI exports');
assert.ok(WebAssembly.Module.exports(module).some(x=>x.name==='__l1_remaining'&&x.kind==='global'));

const reg=JSON.parse(pkg('registration.json').toString());
assert.equal(Object.keys(reg.before).length,133);
assert.equal(Object.keys(reg.after).length,137);
for(const [name,handler] of Object.entries(reg.before))
  assert.equal(reg.after[name],handler,name);
const previousReg=readFileSync('/tmp/lx-linprog-link-v2-20261215/registration.json');
assert.equal(hash(previousReg),'7b3ab726dabf6346df68202348dd47f6e2556db8ab46df269f17a449878fc01f');
const beforeFFT=JSON.parse(previousReg).after;
assert.equal(Object.keys(beforeFFT).length,136);
for(const [name,handler] of Object.entries(beforeFFT))assert.equal(reg.after[name],handler,name);
assert.deepEqual(Object.keys(reg.after).filter(k=>!(k in beforeFFT)),['scipy.fft._duccfft.pyduccfft']);

const empty=Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]);
const {createWasiRunner}=await import(pathToFileURL(loader).href);
const run=createWasiRunner(module,archive,new Uint8Array(0),empty);
const start=performance.now();
const fuel=650_000_000, result=run(src,{fuel});
const receipt={
 scope:'offline_isolated_archived_LX_WASI_native_SciPy_HiGHS_and_duccfft_candidate',
 experiments:1,source_sha256:hash(src),candidate_wasm_sha256:hash(wasm),candidate_wasm_bytes:wasm.length,
 candidate_zip_sha256:hash(archive),candidate_zip_bytes:archive.length,wasm_limits:limits,
 equal_import_abi:true,equal_export_abi:true,preserved_registrations:136,added_registrations:1,instrumented,meterFunctions,prior_ZIP_entries_preserved:2670,
 fuel_cap:fuel,guest_wall_ms:Math.round(performance.now()-start),stdout_sha256:hash(result.stdout),
 stderr_sha256:hash(result.stderr),stdout_bytes:Buffer.byteLength(result.stdout),stderr_bytes:Buffer.byteLength(result.stderr),
 ...result,
};
let pass=false,numerical=null;
if(result.exit_code===0&&result.termination===null&&result.stderr===''&&receipt.stdout_bytes<4000){
 const lines=result.stdout.split('\n');
 if(lines.length===3&&lines[2]===''){
   const caps=JSON.parse(lines[0]).native; numerical=JSON.parse(lines[1]);
   pass=caps['scipy.linalg._fblas']===1&&caps['scipy.optimize._highspy._core']===1&&
      caps['scipy.optimize._highspy._highs_options']===1&&numerical.status===0&&
      Array.isArray(numerical.x)&&numerical.x.length===2&&numerical.x.every(Number.isFinite)&&
      Number.isFinite(numerical.fun)&&Math.abs(numerical.x[0]-3)<1e-9&&Math.abs(numerical.x[1])<1e-9&&
      numerical.x.every(x=>x>=-1e-9)&&numerical.x[0]+numerical.x[1]>=3-1e-9&&
      Math.abs(numerical.fun-3)<1e-9&&result.fuel_used>0&&result.fuel_used<=fuel;
 }
}
console.log(JSON.stringify({...receipt,numerical, status:pass?'actual_WASI_real_SciPy_linprog_local_pass':'guest_failed_original_LP_not_pass'}));
if(!pass) process.exitCode=1;
