// JW1: genuine CPU guard and next import boundary; exactly one offline LX guest when --run is supplied.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {closeSync,fsyncSync,mkdirSync,openSync,readFileSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
const [wasm,expectedWasm,stdlib,loaderDir,assetsDir,journal,mode,...rest]=process.argv.slice(2);
assert.ok(wasm&&/^[0-9a-f]{64}$/.test(expectedWasm)&&stdlib&&loaderDir&&assetsDir&&
  ((mode==='--run'&&journal&&journal!=='-')||(mode==='--verify-only'&&journal==='-'))&&!rest.length);
const sha=b=>createHash('sha256').update(b).digest('hex');
const pin=(file,expected)=>{const bytes=readFileSync(file);assert.equal(sha(bytes),expected,file);return bytes;};
const shims={
 'site-wasi-runtime.mjs':'4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5',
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
for(const [name,h] of Object.entries(shims)) pin(resolve(loaderDir,name),h);
const binary=pin(wasm,expectedWasm);
const z=pin(stdlib,'1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362');
const fonts=pin(resolve(assetsDir,'fonts.raw'),'4e7ca73111eb681e91889c923f5d646ea33d91a7356d8c3564e24522eadb8776');
const manifest=pin(resolve(assetsDir,'runtime-archive.json'),'4564d0d078787e2a80160853585b7f78c8d6763ada820f70cde593a3c948b038');
const table=JSON.parse(manifest).paths;
const proj=pin(fileURLToPath(new URL('./project.zip',import.meta.url)),
  'e16c5a09ea4d393e91fdf6bb3a84dc0911d77fb970a72d911798b76181460a17');
const source=pin(fileURLToPath(new URL('./probe.py',import.meta.url)),
  '1cfc6ac2ab9589ba97c7dca0372b6f044d8bf5874f326ecc61b9a349fec43a61');
assert.ok(binary.length<32*1024*1024&&z.length<32*1024*1024&&proj.length<=256*1024&&source.length<=16384);
assert.equal(sha(JSON.stringify(table)),'16323419eb3ed4ea0850370bcfcc28f357ec7119effbb23b22701430c6584cf8');
let p=8, memory;
const leb=()=>{let x=0;for(let s=0;s<35;s+=7){assert.ok(p<binary.length);const v=binary[p++];x+=(v&127)*2**s;if(v<128)return x;}throw Error("LEB");};
while(p<binary.length){const id=binary[p++],n=leb();assert.ok(p+n<=binary.length&&id!==8);if(id===5)memory=binary.subarray(p,p+n);p+=n;}
assert.deepEqual(memory,Buffer.from([1,1,0x80,5,0x80,12]));
assert.ok(WebAssembly.validate(binary),'engine rejected verified module');
const compiled=new WebAssembly.Module(binary);
const imports=WebAssembly.Module.imports(compiled);
assert.ok(imports.length===42&&imports.every(i=>i.module==='wasi_snapshot_preview1'&&i.kind==='function'));
assert.equal(sha(imports.map(i=>i.name).sort().join(' ')),
  'fc079c149639d7091ea84f471049a33fef6e27acbe407dce793c278ce447def3');
assert.deepEqual(WebAssembly.Module.exports(compiled).map(x=>[x.name,x.kind]),[
 ['memory','memory'],['_start','function'],['__l1_remaining','global']]);
globalThis.fetch=()=>{throw Error('offline');};
const {createWasiRunner}=await import(pathToFileURL(resolve(loaderDir,'site-wasi-runtime.mjs')).href);
const invoke=createWasiRunner(compiled,z,fonts,table);
const caps={scope:'offline LX; genuine JAX CPU guard and subsequent startup boundary',
  wasm_sha256:expectedWasm,stdlib_sha256:sha(z),loader_sha256:shims['site-wasi-runtime.mjs'],
  shim_manifest_sha256:sha(JSON.stringify(shims)),source_sha256:sha(source),project_sha256:sha(proj),
  fonts_sha256:sha(fonts),font_manifest_sha256:sha(manifest),node:process.version,
  runner_sha256:sha(readFileSync(fileURLToPath(import.meta.url))),
  fuel_cap:300000000,memory_mib:96,stdout_cap:4000,stderr_cap:2000};
if(mode==='--verify-only'){console.log(JSON.stringify({...caps,guest_calls:0,loader_admission:true}));process.exit(0);}
mkdirSync(journal,{mode:0o700});
function record(file,obj){
 const n=openSync(resolve(journal,file),'wx',0o600);
 try{writeFileSync(n,JSON.stringify(obj,null,2)+'\n');fsyncSync(n);}finally{closeSync(n);}
}
record('attempt.json',{...caps,state:'pending_or_started'});
const begin=performance.now();
let result,r;
try{
 result=invoke(source.toString('utf8'),{fuel:caps.fuel_cap,projectFiles:[{name:'project.zip',data:proj}]});
 r={...caps,...result,guest_calls:1,stop_observed:true,elapsed_ms:performance.now()-begin,
    stdout_sha256:sha(result.stdout),stdout_bytes:Buffer.byteLength(result.stdout),stderr_bytes:Buffer.byteLength(result.stderr),pass:false};
 const t=JSON.parse(result.stdout);
 assert.ok(result.exit_code===0&&!result.stderr&&result.termination===null&&result.fuel_used>0&&result.fuel_used<=caps.fuel_cap);
 assert.ok(t.guard==='jaxlib.cpu_feature_guard'&&t.genuine_builtin===true&&t.guard_return===null&&
   t.jaxlib==='0.5.3'&&t.jax_import==='BLOCKED'&&t.missing==='jaxlib.utils'&&
   t.traceback.some(x=>x[0]==='jax._src.lib'));
 r.pass=true;
}catch(e){
 r=r??{...caps,stop_observed:true,invocation_returned:false,elapsed_ms:performance.now()-begin,pass:false};
 r.reason=String(e).replaceAll(resolve(journal),'$ATTEMPT').slice(0,500);
}
record('terminal.json',r);console.log(JSON.stringify(r));if(!r.pass)process.exitCode=1;
