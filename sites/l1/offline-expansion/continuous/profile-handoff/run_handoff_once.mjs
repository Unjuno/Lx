// Mount exact recorded producer bytes into the distinct archived sparse WASI profile.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {existsSync, readFileSync, writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';

const [, , r, a, prod, prodPair, work] = process.argv;
assert.ok(r && a && prod && prodPair && work);
const runtime=resolve(r), archived=resolve(a), stage=resolve(work);
const local=f=>resolve(stage,f);
const hash=x=>createHash('sha256').update(x).digest('hex');
const pin=(path,sha)=>{
  const bytes=readFileSync(path);
  assert.equal(hash(bytes),sha,path);
  return bytes;
};
const sum=hash;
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

const producerWasm='d78784c3d9e733141adbd942b012e9ec2073c3191089df4ffe20947b271a8a4a';
const producerZip='5b5769f8f255cb6ee2cf6ac0c07be4dea0220958cbf6ced6bb93acab5dc3e295';
const producerSource='de47546d92ef31467eed6dedc746165cefb7ccb6f5014531b5e5422ddcbb267f';
const producerReceipt='6f13ba776051fd39e18fb4e6f719a08b616ba5b8675e402aeb4c00aa044c13e8';
pin(resolve(prodPair,'compact','candidate.compact.wasm'),producerWasm);
pin(resolve(prodPair,'..','lx-wave13-interp-link','static-closure-v5','candidate-stdlib.zip'),producerZip);
pin(resolve(prod,'fixture_axis1.py'),producerSource);
const prior=JSON.parse(pin(resolve(prod,'guest-terminal.json'),producerReceipt));
assert.equal(prior.verified,true);
assert.equal(prior.stop_observed,true);
assert.equal(prior.candidate_sha256,producerWasm);
assert.equal(prior.zip_sha256,producerZip);
assert.equal(prior.source_sha256,producerSource);
const inputSHA='de613806cde54654267cdb15b405cb43646ffa6a63abb5d83b021740742b5749';
assert.equal(prior.stdout_sha256,inputSHA);
const data=pin(local('handoff.bin'),inputSHA);
assert.deepEqual(data,Buffer.from(prior.stdout,'utf8'));
assert.equal(data.length,225);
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
const sourceSHA='1b6289124e8f5dda4fcd5d13f837d125d032159e9933170178970721cd929e66';
const source=pin(local('sparse_consume.py'),sourceSHA);
assert.ok(source.length<=16384 && !source.includes(0));
pin(local('oracle_handoff.py'),'0163597ec85a196e13426f175bd7f828f56b16887b9ef7c4993b4968ca6bda14');
const expectedSHA='adaf3037348c85849630cdb0425c9ecb834d4b7961909b6deb398d9164685a26';
const expected=pin(local('expected-consumer.json'),expectedSHA);
const attempt=local('consumer-attempt.json'), terminal=local('consumer-terminal.json');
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
const fuel=650000000;
const identity={
  scope:'offline exact interpolation-to-sparse handoff through owner-archive in-memory read-only dataset mount',
  producer:{artifact_sha256:producerWasm,zip_sha256:producerZip,receipt_sha256:producerReceipt,
            fixture_sha256:producerSource,fresh_guest_calls:0},
  consumer:{artifact_sha256:consumerWasm,zip_sha256:consumerZip,source_sha256:sourceSHA,
            expected_sha256:expectedSHA,memory_max_mib:96,fuel_cap:fuel},
  dataset:{bytes:data.length,sha256:inputSHA,path:'/work/dataset.bin',read_only:true,mount_binary_limit:262144},
  archived_loader_sha256:policy,hosted_transfer:false,replayed_previous_guest:false
};
writeFileSync(attempt,JSON.stringify({...identity,state:'invocation_pending_or_started'})+'\n',{flag:'wx',mode:0o600});
const begin=performance.now();
const out=run(source.toString('utf8'),{fuel,datasetBytes:data});
const verified=out.exit_code===0 && out.termination===null && out.stderr==='' &&
               Number.isInteger(out.fuel_used) && out.fuel_used>0 && out.fuel_used<=fuel &&
               Buffer.from(out.stdout).equals(expected);
const evidence={...identity,verified,guest_calls:1,stop_observed:true,
                elapsed_ms:Math.round(performance.now()-begin),stdout_bytes:Buffer.byteLength(out.stdout),
                stdout_sha256:hash(out.stdout),stderr_bytes:Buffer.byteLength(out.stderr),...out};
writeFileSync(terminal,JSON.stringify(evidence)+'\n',{flag:'wx',mode:0o600});
console.log(JSON.stringify(evidence));
if(!verified) process.exitCode=1;

