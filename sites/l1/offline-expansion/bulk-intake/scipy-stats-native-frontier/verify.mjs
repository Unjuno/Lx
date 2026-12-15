import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,statSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';

const [runtimeArg,projectArg]=process.argv.slice(2);
assert(runtimeArg&&projectArg&&process.argv.length===4,
 'usage: node verify.mjs ARCHIVED_RUNTIME EXACT_OPTIMIZE_PREFIX_ZIP');
const runtime=resolve(runtimeArg);
const hash=x=>createHash('sha256').update(x).digest('hex');
const loader=resolve(runtime,'site-wasi-runtime.mjs');
assert.equal(hash(readFileSync(loader)),'a457750026b2f1e8cad2ab8f707895e7ea2d267415ec9066a1b9dea940a1bb83');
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
const wasm = gunzipSync(readFileSync(resolve(runtime, 'python315-metered.wasm.gz')),{maxOutputLength:64*1024*1024});
const stdlib = gunzipSync(readFileSync(resolve(runtime, 'research-integrated.zip.gz')),{maxOutputLength:64*1024*1024});

assert.equal(hash(wasm),'03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652');
assert.equal(hash(stdlib),'b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1');
assert.equal(statSync(projectArg).size,43_467);
const project=readFileSync(projectArg);
assert.equal(hash(project),'7074940c4a9910445aaa10fee1e5b43b4616565b637314f1b14f53b9a5cebe4c');
const source=readFileSync(new URL('./native_frontier_canary.py',import.meta.url),'utf8');
assert.equal(hash(source),'6f33bc82133a433c560e109c6e6c900120e0268683bf0b7a255b1ec586d58c08');
globalThis.fetch=()=>{throw Error('archived offline verification');};
const noPlot=Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]);
const {createWasiRunner}=await import(pathToFileURL(loader).href);
const run=createWasiRunner(new WebAssembly.Module(wasm),stdlib,new Uint8Array(0),noPlot);
const result=run(source,{fuel:600_000_000,projectFiles:[{name:'project.zip',data:project}]});
assert.equal(result.exit_code,0,JSON.stringify(result));
assert.equal(result.stderr,'');
assert.equal(result.termination,null);
const values=JSON.parse(result.stdout);
assert.equal(values.milp.module,'scipy.optimize._highspy._core');
assert.equal(values.milp.kind,'ModuleNotFoundError');
assert.deepEqual(values.linear_constraint,{status:'pass',value:[[4],[3]]});
assert.deepEqual(values.elementwise_find_root,{status:'pass',value:[3,4]});
console.log(JSON.stringify({scope:'distinct_local_optimize_native_frontier_no_stats_overlay',
 project_sha256:hash(project),source_sha256:hash(source),stdout_sha256:hash(result.stdout),
 stdout_bytes:Buffer.byteLength(result.stdout),python:result.python_version,fuel:result.fuel_used,
 values}));
