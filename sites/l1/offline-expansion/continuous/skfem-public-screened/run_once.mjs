// One local-only pass, using the same archived sparse profile as profile-handoff.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {existsSync, readFileSync, writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';

import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const [, , r, a, journal] = process.argv;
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

const consumerWasm='bb878c60818deec9fc1fccbba1879b1a72ace341633ad28131740086095d2066';
const consumerZip='1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362';
const binary=pin(resolve(archived,'l1-scipy-special-sizeopt-abi.metered.wasm'),consumerWasm);
const zipped=pin(resolve(archived,'research-integrated-scipy.zip.gz'),
                 '31fcbe2afc2f6297c52b00c71664528c99466ecded448b739b980f2175ffe559');
const lib=gunzipSync(zipped,{maxOutputLength:32*1024*1024});
assert.equal(hash(lib),consumerZip);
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
const sourceSHA='040a1437cbe15efafd700dd1bb049924129d14ca7989a1f9f3a791224a087cb7';
const oracleSHA='e226f2eccfe5a1a66578cf8b6a7dade9e010d52be67ee88b9970f1323858e33e';
const manifestSHA='f53da06327a1afaa55d37ad277ba955063affb312e773a0f6191e13c1f454ac3';
const source=pin(local('screened_poisson.py'),sourceSHA);
assert.ok(source.length<=16384 && !source.includes(0));
pin(local('oracle.py'),oracleSHA);
pin(local('source-manifest.json'),manifestSHA);
const basisSHA='fe0850140026bcb149f7ae50c9460e053621d1a341feb72e8664c3e892ee2525';
const basis=pin(resolve(journal,'project.zip'),basisSHA);
assert.equal(basis.length,143459);
const attempt=resolve(journal,'fem-attempt.json'), terminal=resolve(journal,'fem-terminal.json');
assert.ok(!existsSync(attempt)&&!existsSync(terminal),'previous attempt exists; no replay');
const mod=new WebAssembly.Module(binary);
const imports=WebAssembly.Module.imports(mod);
assert.equal(imports.length,42);
assert.ok(imports.every(x=>x.module==='wasi_snapshot_preview1'&&x.kind==='function'));
assert.deepEqual(WebAssembly.Module.exports(mod).map(x=>[x.name,x.kind]),
                 [['memory','memory'],['_start','function'],['__l1_remaining','global']]);
const {createWasiRunner}=await import(pathToFileURL(loader).href);
const noPlot=Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]);
const run=createWasiRunner(mod,lib,new Uint8Array(0),noPlot);
const fuel=520000000;
const identity={
  scope:'offline archived sparse WASI; genuine scikit-fem 11.0.0 screened-Poisson assembly, Dirichlet condensation and PCG',
  wasm_sha256:consumerWasm,zip_sha256:consumerZip,source_sha256:sourceSHA,oracle_sha256:oracleSHA,
  upstream_tag_commit:'f598e787feadcc63f077e41bf95d93a784f6c172',source_manifest_sha256:manifestSHA,
  source_zip_sha256:basisSHA,source_zip_bytes:basis.length,memory_max_mib:96,fuel_cap:fuel,archived_loader_sha256:policy,hosted_transfer:false,
  stdout_cap_bytes:4000,stderr_cap_bytes:2000
};
writeFileSync(attempt,JSON.stringify({...identity,state:'invocation_pending_or_started'})+'\n',{flag:'wx',mode:0o600});
const begin=performance.now();
const out=run(source.toString('utf8'),{fuel,projectFiles:[{name:'project.zip',data:basis}]});
const elapsed=Math.round(performance.now()-begin);
const check=spawnSync('python3',['-BI',local('oracle.py')],{input:out.stdout,encoding:'utf8',timeout:5000});
const verified=out.exit_code===0 && out.termination===null && out.stderr==='' &&
               Number.isInteger(out.fuel_used) && out.fuel_used>0 && out.fuel_used<=fuel &&
               Buffer.byteLength(out.stdout)<4000 && check.status===0;
let output_phase=null;
try{output_phase=JSON.parse(out.stdout).phase ?? null;}catch{}
const evidence={...identity,verified,output_phase,guest_calls:1,stop_observed:true,
                elapsed_ms:elapsed,stdout_bytes:Buffer.byteLength(out.stdout),stdout_sha256:hash(out.stdout),
                oracle_errors:verified?JSON.parse(check.stdout):null,stderr_bytes:Buffer.byteLength(out.stderr),...out};
writeFileSync(terminal,JSON.stringify(evidence)+'\n',{flag:'wx',mode:0o600});
console.log(JSON.stringify(evidence));
if(!verified) process.exitCode=1;
