import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';

assert.equal(process.argv.length,6);
const [wasmPath,donor,probePath,target]=process.argv.slice(2).map(x=>resolve(x));
const hash=x=>createHash('sha256').update(x).digest('hex');
const wasm=readFileSync(wasmPath), probe=readFileSync(probePath,'utf8');
const zip=gunzipSync(readFileSync(resolve(donor,'research-integrated.zip.gz')),{maxOutputLength:64*1024*1024});
const loader=resolve(donor,'site-wasi-runtime.mjs');
assert.equal(wasm.length,Number('32716127'));
assert.equal(hash(wasm),'cef0d3879281d5156e655a136667854641328592d9c87616245e35dc5df0aa31');
assert.equal(hash(probe),'fcf117c0dbc185661ba10d1b6b2295f20ccad9a76b6bddafa6771cd56e8b3373');
assert.equal(hash(zip),'b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1');
assert.equal(hash(readFileSync(loader)),'a457750026b2f1e8cad2ab8f707895e7ea2d267415ec9066a1b9dea940a1bb83');
const shim={
  'shim/dist/debug.js':'a91848ee180529e2a60c05dfb9584cad19cd4e1c6f391fdb76a938bcae4c0328',
  'shim/dist/fd.js':'9e82e1fc1bfd3e3573f64349dc42b4b624ed61d24e5c553f2bb4d041444f166c',
  'shim/dist/fs_mem.js':'85dbc9e0ee784d9ff8b55452644e00bf7058e32355aab974f8b71d7d85772324',
  'shim/dist/fs_opfs.js':'4b96aaeb5ac5986cf802cbf22b975c656682d22a38248160c96fc2ded5644869',
  'shim/dist/index.js':'7e2fd52ee3f728bb0b1d6e449724e0f13e3d586bb25bde6e02a66366175b5605',
  'shim/dist/strace.js':'ece435d3784d928d02bff4d015b7cb686f8c06de8536ff9f8ebc38a8f403a3be',
  'shim/dist/wasi.js':'168eb977a826f75ab0c39f9322f78cc58dbd5b233019ad1d6a7e940af8a7c4aa',
  'shim/dist/wasi_defs.js':'0db0f42ba330749a7b05095ea1fd0ff63fd2b30e84cead30fe4c28359d15f194',
  'shim/package.json':'4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c',
};
for(const [name,want] of Object.entries(shim)) assert.equal(hash(readFileSync(resolve(donor,name))),want,name);
const fuel=350000000;
const start={scope:'isolated_sklearn_1_6_1_sparsefuncs_fast_csr_row_norms',hosted:false,guest_limit:1,fuel_cap:fuel,
 memory_pages:[640,1536],project_files:0,wasm_sha256:hash(wasm),probe_sha256:hash(probe),stdlib_sha256:hash(zip),
 loader_sha256:hash(readFileSync(loader)),runner_sha256:hash(readFileSync(new URL(import.meta.url))),
 node:process.version};
mkdirSync(target);
writeFileSync(resolve(target,'started.json'),JSON.stringify(start,null,2)+'\n',{flag:'wx'});
const t=performance.now();
const table=Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]);
const {createWasiRunner}=await import(pathToFileURL(loader).href);
const runner=createWasiRunner(new WebAssembly.Module(wasm),zip,new Uint8Array(0),table);
const result=runner(probe,{fuel});
const rec={...start,wall_ms:Math.round(performance.now()-t),stdout_sha256:hash(result.stdout),result};
writeFileSync(resolve(target,'terminal.json'),JSON.stringify(rec,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(rec));
assert.equal(result.exit_code,0);
assert.equal(result.termination,null);
assert.equal(result.stderr,'');
assert.equal(hash(result.stdout),'4c41960fc0bbfb27c569efd21acb61949f6e0dbd649134db27249c68e101c9cf');
