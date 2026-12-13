// Offline local Worker + real CPython/WASI integration. No network or Sites calls.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,createReadStream} from 'node:fs';
import {resolve,dirname,join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {Readable} from 'node:stream';
import {performance} from 'node:perf_hooks';

const [rootArg, casesArg] = process.argv.slice(2);
if (!rootArg || !casesArg) throw Error('usage: node verify_general.mjs RESTORED_DIR CASES_JSON');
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
 async get(k){
  const o=memory.get(k);if(!o)return null;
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
// Synthetic local integration cases: never touch live Sites or private data.
const cases=JSON.parse(readFileSync(casesPath,'utf8'));
const depCase=cases.find(x=>x.name==='dataset-patsy');
assert.ok(depCase);
const dataPut=async bytes=>{
 const id=sha(bytes);
 const r=await call('runner_dataset_put',{base64:Buffer.from(bytes).toString('base64'),expected_sha256:id});
 assert.equal(r.dataset_id,id);return id;
};
const depIds=[];
for(const p of depCase.bundles)depIds.push(await dataPut(readFileSync(resolve(dirname(casesPath),p))));
const project=readFileSync(resolve(dirname(casesPath),'general-project.zip'));
const project_id=await dataPut(project);
const data=Buffer.from('1,2,3'),dataset_id=await dataPut(data);
const summary=[];
let serial=0;
async function execute(tool,args,label,expected='succeeded'){
 const request_id='general-local-'+(++serial);
 const before=starts;
 const accepted=await call(tool,{request_id,...args});
 assert.equal(accepted.state,'queued',JSON.stringify(accepted));
 const receipt=await call('runner_request_receipt',{request_id,expected_fingerprint:accepted.execution_manifest.request_fingerprint});
 assert.equal(receipt.job_id,accepted.job_id);assert.equal(starts,before);
 await call('runner_continue',{job_id:accepted.job_id});
 const result=await call('runner_result',{job_id:accepted.job_id});
 assert.equal(result.state,expected,JSON.stringify(result));assert.equal(result.stop_observed,true);
 assert.equal(starts,before+1);
 assert.deepEqual(await call('runner_result',{job_id:accepted.job_id}),result);
 assert.equal(starts,before+1);
 const row={name:label,request_id,job_id:result.job_id,attempt_id:result.attempt_id,
  manifest:result.execution_manifest,state:result.state,stop_observed:result.stop_observed,
  result:result.result??null,error:result.error??null,guest_starts:starts-before,guest_elapsed_ms:Math.round(elapsed*10)/10};
 summary.push(row);console.log(JSON.stringify({kind:'case',...row}));
 return {request_id,accepted,result,args,tool};
}
async function readBinary(job){
 const m=job.result.binary_artifact;
 assert.equal(m.dataset_id,m.sha256);
 const chunks=[];
 const before=starts;
 for(let offset=0;offset<m.bytes;offset+=8192){
  const length=Math.min(8192,m.bytes-offset);
  const p=await call('runner_binary_read',{job_id:job.job_id,offset,length});
  const bytes=Buffer.from(p.base64,'base64');
  assert.equal(p.sha256,m.sha256);assert.equal(p.offset,offset);assert.equal(p.length,length);
  assert.equal(bytes.length,length);assert.equal(sha(bytes),p.chunk_sha256);
  chunks.push(bytes);
 }
 const all=Buffer.concat(chunks);
 assert.equal(all.length,m.bytes);assert.equal(sha(all),m.sha256);assert.equal(starts,before);
 return all;
}
const cap2=await call('runner_capabilities',{});
assert.equal(cap2.general_execution.artifact.max_bytes,65536);
const firstArgs={project_id,entry_module:'main',argv:['2'],inputs:{dependency_ids:depIds,artifact:'binary',retain_result:true},
 dataset:{dataset_id,offset:0,length:data.length}};
const first=await execute('runner_project_run',firstArgs,'project-two-modules-dataset-patsy-binary');
assert.equal(first.result.execution_manifest.project.project_id,project_id);
assert.deepEqual(first.result.execution_manifest.dependency_ids,depIds);
assert.equal(first.result.execution_manifest.dataset.dataset_id,dataset_id);
assert.equal(first.result.execution_manifest.result_retention,'archived');
const checkpoint=await readBinary(first.result);
assert.deepEqual(JSON.parse(checkpoint),{rows:3,last:6});
const m=first.result.result.binary_artifact;
const second=await execute('runner_dataset_run',{
 code:"import json,os,io,numpy as np\nwith open('/work/dataset.bin','rb') as f: d=json.load(f)\nb=io.BytesIO(); np.save(b,np.arange(d['rows'],dtype=np.int64)+d['last'],allow_pickle=False)\nos.write(int(os.environ['L1_ARTIFACT_FD']),b.getvalue())\nprint('npy checkpoint')",
 dataset_id:m.dataset_id,offset:0,length:m.bytes,inputs:{artifact:'binary',retain_result:true}},'json-to-numpy-checkpoint');
const npy=await readBinary(second.result);
assert.deepEqual([...npy.subarray(0,6)],[147,78,85,77,80,89]);
const n=second.result.result.binary_artifact;
const third=await execute('runner_dataset_run',{
 code:"import numpy as np\nwith open('/work/dataset.bin','rb') as f: a=np.load(f,allow_pickle=False)\nassert a.tolist()==[6,7,8]\nprint(int(a.sum()))",
 dataset_id:n.dataset_id,offset:0,length:n.bytes,inputs:{retain_result:true}},'resume-numpy-checkpoint');
assert.equal(third.result.result.stdout,'21\n');
const exact=await execute('runner_submit_site_wasi',{code:"import os\nos.write(int(os.environ['L1_ARTIFACT_FD']),b'x'*65536)",inputs:{artifact:'binary',retain_result:true}},'artifact-exact-64KiB');
assert.equal((await readBinary(exact.result)).length,65536);
const overflow=await execute('runner_submit_site_wasi',{code:"import os\nos.write(int(os.environ['L1_ARTIFACT_FD']),b'x'*65537)",inputs:{artifact:'binary',retain_result:true}},'artifact-over-limit','failed');
assert.equal(overflow.result.result.binary_artifact,undefined);
assert.match(String(overflow.result.error),/artifact_too_large/);
const legacyProject=await dataPut(readFileSync(resolve(dirname(casesPath),'legacy-project.zip')));
const legacy=await execute('runner_project_run',{project_id:legacyProject,dependency_id:depIds[0],entry_module:'main'},'legacy-project-single-dependency');
assert.equal(legacy.result.result.stdout,'legacy project ok\n');
const csv=await execute('runner_submit_site_wasi',{code:"import csv,io,os\nb=io.StringIO(); csv.writer(b,lineterminator='\\n').writerows([[1,2],[3,4]])\nos.write(int(os.environ['L1_ARTIFACT_FD']),b.getvalue().encode())",inputs:{artifact:'binary',retain_result:true}},'csv-artifact');
assert.equal((await readBinary(csv.result)).toString('utf8'),'1,2\n3,4\n');
const fuel=await execute('runner_submit_site_wasi',{code:'while True: pass',inputs:{fuel:20000000,retain_result:true}},'fuel-exhaustion','failed');
assert.equal(fuel.result.result.termination,'fuel_exhausted');
const mem=await execute('runner_submit_site_wasi',{code:'a=bytearray(100*1024*1024)',inputs:{retain_result:true}},'guest-memory-limit','failed');
assert.equal(mem.result.stop_observed,true);
const invalid=await call('runner_binary_read',{job_id:exact.result.job_id,offset:65535,length:2});
assert.equal(invalid.code,'invalid_artifact_range');
assert.equal((await call('runner_project_run',{request_id:'bad-legacy-mix',...firstArgs,dependency_id:depIds[0]})).code,'invalid_dependency_ids');
assert.equal((await call('runner_project_run',{request_id:'bad-dataset-range',...firstArgs,dataset:{dataset_id,offset:data.length,length:1}})).code,'invalid_dataset_range');
const protectedKey='research-runner/v1/datasets/'+m.dataset_id;
const intact=memory.get(protectedKey);
memory.set(protectedKey,{...intact,data:new Uint8Array(m.bytes)});
assert.equal((await call('runner_binary_read',{job_id:first.result.job_id,offset:0,length:1})).code,'artifact_integrity_mismatch');
memory.set(protectedKey,intact);
// Inject one archive-write failure, after terminal persistence; retry the same job only.
const req='archive-fault';
const queued=await call('runner_submit_site_wasi',{request_id:req,code:'print(77)',inputs:{retain_result:true}});
const originalPut=bucket.put;let fault=true;
bucket.put=async function(k,...a){if(fault&&k.includes('/archived-result/')){fault=false;throw Error('mock archive write interrupted');}return originalPut.call(this,k,...a);};
const pre=starts;
assert.equal((await call('runner_continue',{job_id:queued.job_id})).code,'storage_or_runtime_error');
assert.equal(starts,pre+1);
assert.equal((await call('runner_result',{job_id:queued.job_id})).state,'running');
assert.equal((await call('runner_continue',{job_id:queued.job_id})).state,'succeeded');
assert.equal(starts,pre+1);
bucket.put=originalPut;
console.log(JSON.stringify({kind:'archive_fault',pass:true,job_id:queued.job_id,guest_starts:starts-pre,receipt:await call('runner_request_receipt',{request_id:req})}));
// Exercise real eviction by completing 25 new tiny WASI jobs.
for(let i=0;i<25;i++){
 const q=await call('runner_submit_site_wasi',{request_id:'evict-'+i,code:'print(1)'});
 assert.equal(q.state,'queued');await call('runner_continue',{job_id:q.job_id});
 assert.equal((await call('runner_result',{job_id:q.job_id})).state,'succeeded');
}
const stateKey='research-runner/v1/state.json';
const localState=JSON.parse(memory.get(stateKey).data);
assert.ok(!localState.past.some(x=>x.id===first.result.job_id));
const before=starts;
const archived=await call('runner_result',{job_id:first.result.job_id});
assert.deepEqual(archived,first.result);
assert.equal((await call('runner_request_receipt',{request_id:first.request_id})).stop_observed,true);
assert.equal((await call(first.tool,{request_id:first.request_id,...first.args})).job_id,first.result.job_id);
assert.equal(starts,before);
assert.deepEqual(await readBinary(archived),checkpoint);
const changed=await call(first.tool,{request_id:first.request_id,...first.args,argv:['9']});
assert.equal(changed.code,'idempotency_conflict');
console.log(JSON.stringify({kind:'eviction',pass:true,completed_extra_jobs:25,job_id:first.result.job_id,
 archived_receipt:await call('runner_request_receipt',{request_id:first.request_id}),binary_sha256:m.sha256,retrieval_guest_starts:starts-before}));
// Simulate clock age without changing production or machine time.
const current=localState.past[0];
current.finished_at=Date.now()-25*60*60*1000;
memory.set(stateKey,{...memory.get(stateKey),data:JSON.stringify(localState)});
assert.equal((await call('runner_result',{job_id:current.id})).state,'result_not_retained');
assert.deepEqual(await call('runner_result',{job_id:first.result.job_id}),first.result);
const badArchive='research-runner/v1/archived-result/'+first.result.job_id+'.json';
const originalArchive=memory.get(badArchive), corrupted=JSON.parse(originalArchive.data);
corrupted.fingerprint='0'.repeat(64);
memory.set(badArchive,{...originalArchive,data:JSON.stringify(corrupted)});
assert.equal((await call('runner_result',{job_id:first.result.job_id})).code,'storage_or_runtime_error');
memory.set(badArchive,originalArchive);
assert.equal(starts,before);
console.log(JSON.stringify({kind:'summary',cases:summary.length,extra_eviction_jobs:25,archive_fault_recovery:true,archive_integrity_fail_closed:true,binary_integrity_fail_closed:true,failures:0}));
