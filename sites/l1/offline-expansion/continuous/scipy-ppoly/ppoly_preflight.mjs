// Pure original-loader preflight; no guest starts here.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {fileURLToPath} from 'node:url';

const [, , r] = process.argv;
assert.ok(r);
const runtime=resolve(r), stage=fileURLToPath(new URL('.',import.meta.url));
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

const binary=pin(local('linkplan/profile.metered.wasm'),'3d70b3ccc5b849cdf5011a2cc19a315258df88d5ebc0e7036bb7293dae9e119f');
const lib=pin(local('interpolate-ppoly.zip'),'75e844770850a35f78740d2859f1119697fefd8a5fe0b4c5c6f0707dc61fd3eb');
const source=pin(local('ppoly_fixture.py'),'daa873528d96cc3d5e62d5ca893f949192d3fe48e6d98c5ad96aba71a4132c7d');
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
const baseline=pin(local('../metered-profile/profile.metered.wasm'),'7ffd237b1f92c716c8e07a105c696747cf98e1a3870161f4444b63d27af07393');
const original=new WebAssembly.Module(baseline);
const expectedImports=WebAssembly.Module.imports(original);
assert.equal(expectedImports.length,42);
assert.deepEqual(WebAssembly.Module.imports(mod),expectedImports);
assert.deepEqual(WebAssembly.Module.exports(mod),WebAssembly.Module.exports(original));
const terminal=JSON.parse(pin(local('linkplan/terminal.json'),'df3024dfc1f1e19e2f058665970821fed5eb6680bc27807b35267616f71323fa'));
assert.equal(terminal.native_registration_count,52);
assert.equal(terminal.addition,'scipy.interpolate._ppoly');
assert.equal(terminal.guest_called,false);
assert.equal(terminal.sha256,hash(binary));
assert.ok(binary.includes(Buffer.from('scipy.interpolate._ppoly'+String.fromCharCode(0))));
const {createWasiRunner}=await import(pathToFileURL(loader).href);
const noPlot=Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]);
const run=createWasiRunner(mod,lib,new Uint8Array(0),noPlot);
assert.equal(typeof run,'function');
const identity={wasm_sha256:hash(binary),zip_sha256:hash(lib),fixture_sha256:hash(source),loader_sha256:policy,imports:42,registration_count:52,memory_max_mib:96,shim_files:Object.keys(shim).length};
export {run,source,identity,hash};
if(process.argv[1] && pathToFileURL(resolve(process.argv[1])).href===import.meta.url)
  console.log(JSON.stringify({preflight:'PASS',guest_called:false,...identity}));
