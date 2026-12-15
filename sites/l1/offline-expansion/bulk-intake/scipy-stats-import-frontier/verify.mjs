import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,statSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';

const [runtimeArg,mode,projectPath]=process.argv.slice(2);
const fixturePins={
 'stats-prefix':[119_208,'edc32f2826f251d1551b1cf0858f11a695b4049d6ab5bbc0f800c20686159b4d'],
 'stats-plus-spatial':[139_229,'c9f84cb46cbadbc79c3791b6fdbb1e0f12adb66fd922660195223b34134b8f4e'],
};
assert(runtimeArg&&projectPath&&Object.hasOwn(fixturePins,mode)&&process.argv.length===5,
 'usage: node verify.mjs LEGACY_RUNTIME MODE ZIP');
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

assert.equal(statSync(projectPath).size,fixturePins[mode][0]);
const project=readFileSync(projectPath);
assert.equal(hash(project),fixturePins[mode][1]);
const stdlib=gunzipSync(readFileSync(resolve(runtime,'research-integrated.zip.gz')),{maxOutputLength:64*1024*1024});
assert.equal(hash(stdlib),'b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1');
const wasm=gunzipSync(readFileSync(resolve(runtime,'python315-metered.wasm.gz')),{maxOutputLength:64*1024*1024});
assert.equal(hash(wasm),'03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652');
const code=readFileSync(new URL('./closure_canary.py',import.meta.url),'utf8');
const source='MODE='+JSON.stringify(mode)+'\n'+code;
assert.equal(hash(source),mode==='stats-prefix'?'bc9d7447547a7457dc6b42f4d783d850b2a0e68e034f1a0088babffc026a29e5':'5fe4238e61d853622c7425d7e3a193af97c27c16f64876d454420932933f30bd');
globalThis.fetch=()=>{throw Error('archived offline verification');};
const noPlot=Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]);
const {createWasiRunner}=await import(pathToFileURL(loader).href);
const run=createWasiRunner(new WebAssembly.Module(wasm),stdlib,new Uint8Array(0),noPlot);
const result=run(source,{projectFiles:[{name:'project.zip',data:project}]});
assert.equal(result.exit_code,0,JSON.stringify(result));
assert.equal(result.stderr,'');
assert.equal(result.termination,null);
const values=JSON.parse(result.stdout);
assert.equal(values.status,'blocked');
assert.equal(values.scipy,'1.18.1');
assert.equal(values.stats_source,'/work/project.zip/scipy/stats/__init__.py');
if(mode==='stats-prefix'){
 assert.equal(values.kind,'ModuleNotFoundError');
 assert.equal(values.module,'scipy.spatial');
 assert.equal(values.frames.at(-1)[1],40);
}else{
 assert.equal(values.real_cdist_control,5);
 assert.equal(values.kind,'ImportError');
 assert.equal(values.module,'scipy.optimize');
 assert.match(values.message,/cannot import name 'milp'/);
 assert.equal(values.frames.at(-1)[1],42);
}
console.log(JSON.stringify({scope:'bounded_local_wasi_import_frontier',mode,project_sha256:hash(project),wasm_sha256:hash(wasm),
 source_sha256:hash(source),stdout_sha256:hash(result.stdout),stdout_bytes:Buffer.byteLength(result.stdout),
 python:result.python_version,fuel:result.fuel_used,values}));
