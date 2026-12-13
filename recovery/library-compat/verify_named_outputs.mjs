// Offline local Worker + real CPython/WASI integration. No network or Sites calls.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,createReadStream} from 'node:fs';
import {resolve,dirname,join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {Readable} from 'node:stream';
import {performance} from 'node:perf_hooks';

const [rootArg, casesArg] = process.argv.slice(2);
if (!rootArg || !casesArg) throw Error('usage: node verify_named_outputs.mjs RESTORED_DIR CASES_JSON');
const root=resolve(rootArg), casesPath=resolve(casesArg);
const read=(p)=>readFileSync(join(root,p));
const sha=(b)=>createHash('sha256').update(b).digest('hex');
const workerURL=pathToFileURL(join(root,'dist/server/index.js'));
const source=read('dist/server/index.js').toString('utf8');
const build=source.match(/^const l1BuildRuntimeDigest = "([0-9a-f]{64})";/)[1];
// Same Node compatibility substitutions as scripts/validate-artifact.mjs.
const prepared=source
 .replace('import l1FixedModule from "./l1-fixed.wasm";','const l1FixedModule=new WebAssembly.Module(Uint8Array.from('+JSON.stringify([...read('dist/server/l1-fixed.wasm')])+'));')
 .replace('from "./vendor/stablelib/sha256.mjs";','from '+JSON.stringify(new URL('./vendor/stablelib/sha256.mjs',workerURL).href)+';')
 .replace(/import\("(\.\/[^"]+)"\)/g,(_,p)=>'import('+JSON.stringify(new URL(p,workerURL).href)+')');
const {researchCall}=await import('data:text/javascript;base64,'+Buffer.from(prepared).toString('base64'));
const load=(p)=>import(pathToFileURL(join(root,'dist/server/wasi',p)).href);
const {loadPinnedRuntimeZIP}=await load('pinned-archive.mjs');
const {createWasiRunner}=await load('site-wasi-runtime.mjs');
const {archiveSpec:spec}=await load('archive-spec.mjs');
const parts=spec.python.suffix_overlay?.parts??spec.python.parts;
const assets=new Map([
 ...parts.map((p,i)=>[p.sha256,{size:p.bytes,path:join(root,'recovered/v56',i?'zip-tail.bin':'zip-head.bin')}]),
 [spec.fonts.compressed_sha256,{size:spec.fonts.compressed_bytes,path:join(root,'recovered/v43/fonts.bin')}]
]);
const immutable={async get(key){
 const v=assets.get(key.replace('research-runner/runtime-archive/v1/',''));
 if(!v)return null;
 return {size:v.size,body:Readable.toWeb(createReadStream(v.path,{highWaterMark:65536}))};
}};
class DigestStream extends WritableStream{
 constructor(name){
  assert.equal(name,'SHA-256');
  const h=createHash('sha256');let ok,no;
  const digest=new Promise((r,j)=>{ok=r;no=j});
  super({write(c){h.update(c)},close(){ok(h.digest())},abort(c){no(c)}});
  this.digest=digest;
 }
}
const zip=await loadPinnedRuntimeZIP(immutable,spec.python,DigestStream);
const fonts=await loadPinnedRuntimeZIP(immutable,spec.fonts,DigestStream);
const wasm=read('dist/server/wasi/python315-metered.wasm');
const run=createWasiRunner(new WebAssembly.Module(wasm),zip,fonts,spec.paths);
const memory=new Map();let tag=0,starts=0;
const bucket={
 async head(k){const o=memory.get(k);return o?{size:o.data.length}:null},
 async get(k,opts){
  const o=memory.get(k);if(!o)return null;
  if(opts?.range && typeof o.data!=='string'){const {offset,length}=opts.range;const data=o.data.subarray(offset,offset+length);return {range:{offset,length:data.length},size:data.length,body:new Response(data).body};}
  return typeof o.data==='string'?{etag:o.etag,json:async()=>JSON.parse(o.data)}:
    {etag:o.etag,size:o.data.length,body:new Response(o.data).body,arrayBuffer:async()=>new Uint8Array(o.data).buffer};
 },
 async put(k,data,{onlyIf}={}){
  const old=memory.get(k);
  if(onlyIf?.has('If-None-Match')&&old||onlyIf?.has('If-Match')&&onlyIf.get('If-Match')!=='"'+old?.etag+'"')return null;
  const o={data,etag:String(++tag)};memory.set(k,o);return o;
 }
};
let elapsed=0;
const call=(name,args)=>researchCall(bucket,name,args,undefined,p=>{
 starts++;const begin=performance.now();
 const result=run(p.code,{...p.inputs,workspaceFiles:p.workspaceFiles,datasetBytes:p.datasetBytes,datasetFiles:p.datasetFiles,projectFiles:p.projectFiles,dependencyFiles:p.dependencyFiles,directoryFiles:p.directoryFiles,dependencyBootstrap:p.dependencyBootstrap});
 elapsed=performance.now()-begin;return result;
});
const cap=await call('runner_capabilities',{});
assert.equal(cap.runtime_build,build);
assert.equal(cap.default.runtime_archive.python.zip_sha256,sha(zip));
console.log(JSON.stringify({kind:'environment',scope:'local_worker_memory_storage_real_wasi',runtime_build:build,
 python_zip_sha256:sha(zip),wasm_sha256:sha(wasm),node:process.version,platform:process.platform,
 resource_profile:cap.bundle_resource_profile??'v68'}));
// Local storage, actual guest: no live Site.
const specs=['summary','state','metrics','plot_data'].map(name=>({name,max_bytes:262144}));
const cap2=await call('runner_capabilities',{});
assert.equal(cap2.named_outputs.max_total_bytes,1048576);
let i=0,cases=0;
async function execute(name,code,inputs,state='succeeded'){
 const request_id='multioutput-'+(++i),before=starts;
 const q=await call('runner_submit_site_wasi',{request_id,code,inputs});
 assert.equal(q.state,'queued',JSON.stringify(q));
 const receipt=await call('runner_request_receipt',{request_id,expected_fingerprint:q.execution_manifest.request_fingerprint});
 assert.equal(receipt.job_id,q.job_id);assert.equal(starts,before);
 await call('runner_continue',{job_id:q.job_id});
 const r=await call('runner_result',{job_id:q.job_id});
 assert.equal(r.state,state,JSON.stringify(r));assert.equal(r.stop_observed,true);assert.equal(starts-before,1);
 assert.deepEqual(await call('runner_result',{job_id:q.job_id}),r);
 assert.equal(starts-before,1);cases++;
 console.log(JSON.stringify({kind:'case',name,request_id,job_id:r.job_id,attempt_id:r.attempt_id,manifest:r.execution_manifest,state:r.state,result:r.result??null,error:r.error??null,guest_starts:starts-before,guest_elapsed_ms:Math.round(elapsed*10)/10}));
 return {r,q,request_id};
}
async function readOutput(r,m){
 const chunks=[],before=starts;
 for(let offset=0;offset<m.bytes;offset+=8192){
  const length=Math.min(8192,m.bytes-offset);
  const x=await call('runner_output_read',{job_id:r.job_id,name:m.name,offset,length});
  assert.equal(x.name,m.name);assert.equal(x.sha256,m.sha256);assert.equal(x.offset,offset);assert.equal(x.length,length);
  const b=Buffer.from(x.base64,'base64');assert.equal(b.length,length);assert.equal(sha(b),x.chunk_sha256);chunks.push(b);
 }
 const b=Buffer.concat(chunks);assert.equal(sha(b),m.sha256);assert.equal(starts,before);return b;
}
const big=await execute('four-outputs-1MiB',"import os,json\nfds=json.loads(os.environ['L1_OUTPUT_FDS'])\nfor i,name in enumerate(['summary','state','metrics','plot_data']):\n os.write(fds[name],bytes([i+1])*131072)\n os.write(fds[name],bytes([i+1])*131072)\nprint('ok')",{outputs:specs,retain_result:true});
assert.deepEqual(big.r.execution_manifest.outputs,specs.map(s=>({...s,mime_type:'application/octet-stream'})).map(s=>({name:s.name,mime_type:s.mime_type,max_bytes:s.max_bytes})));
assert.equal(big.r.result.stdout,'ok\n');assert.equal(big.r.result.binary_outputs.length,4);
assert.equal(big.r.result.binary_artifact,undefined);assert.equal(big.r.result.output_bytes,undefined);
for(let n=0;n<4;n++){
 const m=big.r.result.binary_outputs[n],b=await readOutput(big.r,m);
 assert.equal(m.name,specs[n].name);assert.deepEqual(b,Buffer.alloc(262144,n+1));
}
console.log(JSON.stringify({kind:'full_readback',pass:true,bytes:1048576,chunks:128,hashes:big.r.result.binary_outputs.map(m=>m.sha256)}));
const refs=big.r.result.binary_outputs.map(m=>({name:m.name,dataset_id:m.dataset_id,offset:0,length:m.bytes,sha256:m.sha256}));
const next=await execute('outputs-to-inputs',"import numpy as np\ns=0\nfor i,n in enumerate(['summary','state','metrics','plot_data']):\n with open('/work/input-'+n+'.bin','rb') as f: a=np.frombuffer(f.read(),dtype=np.uint8)\n assert a.size==262144 and (a==i+1).all();s+=int(a.sum())\nassert s==2621440\nprint(s)",{datasets:refs});
assert.equal(next.r.result.stdout,'2621440\n');
const absent=await execute('missing-output',"import os,json\nfds=json.loads(os.environ['L1_OUTPUT_FDS'])\nos.write(fds['a'],b'1')",{outputs:[{name:'a',max_bytes:4},{name:'b',max_bytes:4}]},'failed');
assert.equal(absent.r.error,'artifact_missing_or_invalid');assert.equal(absent.r.result.binary_outputs,undefined);
const overflow=await execute('overflow-caught-in-guest',"import os,json\nfds=json.loads(os.environ['L1_OUTPUT_FDS'])\nos.write(fds['a'],b'1')\ntry: os.write(fds['b'],b'12345')\nexcept OSError: pass\nelse: raise AssertionError('overflow allowed')",{outputs:[{name:'a',max_bytes:4},{name:'b',max_bytes:4}]},'failed');
assert.equal(overflow.r.error,'artifact_too_large');assert.equal(overflow.r.result.binary_outputs,undefined);
const origPut=bucket.put;
const a=Buffer.from('fault-alpha'),b=Buffer.from('fault-beta');
bucket.put=async function(k,...args){if(k==='research-runner/v1/datasets/'+sha(b))throw Error('simulated storage failure');return origPut.call(this,k,...args)};
const storage=await execute('second-output-storage-failure',"import os,json\nfds=json.loads(os.environ['L1_OUTPUT_FDS'])\nos.write(fds['a'],b'fault-alpha')\nos.write(fds['b'],b'fault-beta')",{outputs:[{name:'a',max_bytes:20},{name:'b',max_bytes:20}],retain_result:true},'failed');
bucket.put=origPut;
assert.equal(storage.r.error,'artifact_storage_failed');assert.equal(storage.r.result.binary_outputs,undefined);
assert.equal((await call('runner_output_read',{job_id:storage.r.job_id,name:'a',offset:0,length:1})).code,'artifact_unavailable');
const before=starts;
for(const inputs of [{outputs:[]},{outputs:[{name:'a',max_bytes:1},{name:'a',max_bytes:2}]},{outputs:[{name:'../a',max_bytes:1}]},{outputs:[{name:'a',max_bytes:262145}]},{outputs:[{name:'a',max_bytes:1}],artifact:'binary'},{outputs:[{name:'a',max_bytes:1}],artifact_limit:2}]){
 const r=await call('runner_submit_site_wasi',{request_id:'invalid-output-'+(++i),code:'print(1)',inputs});
 assert.ok(['invalid_outputs','invalid_input'].includes(r.code),JSON.stringify(r));
}
assert.equal(starts,before);
const invalid=await call('runner_output_read',{job_id:big.r.job_id,name:'summary',offset:262143,length:2});
assert.equal(invalid.code,'invalid_artifact_range');
assert.equal((await call('runner_output_read',{job_id:big.r.job_id,name:'unknown',offset:0,length:1})).code,'artifact_unavailable');
const key='research-runner/v1/datasets/'+big.r.result.binary_outputs[0].sha256,old=memory.get(key);
memory.set(key,{...old,data:Buffer.alloc(262144,9)});
assert.equal((await call('runner_output_read',{job_id:big.r.job_id,name:'summary',offset:0,length:1})).code,'artifact_integrity_mismatch');
memory.set(key,old);
const isolation=await execute('legacy-job-no-new-fds',"import os\nassert 'L1_OUTPUT_FDS' not in os.environ\nos.write(int(os.environ['L1_ARTIFACT_FD']),b'legacy')",{artifact:'binary'});
assert.equal(isolation.r.result.binary_artifact.bytes,6);
assert.equal((await call('runner_binary_read',{job_id:isolation.r.job_id,offset:0,length:6})).base64,Buffer.from('legacy').toString('base64'));
// Force ordinary history eviction with 25 tiny real guest jobs.
for(let j=0;j<25;j++){
 const q=await call('runner_submit_site_wasi',{request_id:'output-evict-'+j,code:'print(1)'});
 assert.equal(q.state,'queued');await call('runner_continue',{job_id:q.job_id});
 assert.equal((await call('runner_result',{job_id:q.job_id})).state,'succeeded');
}
assert.ok(!JSON.parse(memory.get('research-runner/v1/state.json').data).past.some(x=>x.id===big.r.job_id));
const stopped=starts;
const archived=await call('runner_result',{job_id:big.r.job_id});
assert.deepEqual(archived,big.r);
assert.equal((await call('runner_request_receipt',{request_id:big.request_id})).stop_observed,true);
assert.deepEqual(await readOutput(archived,archived.result.binary_outputs[0]),Buffer.alloc(262144,1));
assert.equal(starts,stopped);
console.log(JSON.stringify({kind:'summary',cases,failures:0,extra_eviction_jobs:25,invalid_requests_rejected:6,output_bytes_verified:1048576,archive_read_extra_starts:0,failed_output_metadata_published:false}));
