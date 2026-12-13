// Offline local Worker + real CPython/WASI integration. No network or Sites calls.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,createReadStream} from 'node:fs';
import {resolve,dirname,join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {Readable} from 'node:stream';
import {performance} from 'node:perf_hooks';

const [rootArg, casesArg] = process.argv.slice(2);
if (!rootArg || !casesArg) throw Error('usage: node verify_named_io.mjs RESTORED_DIR CASES_JSON');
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
// Local mock storage + actual WASI, no remote jobs or credentials.
const refs=[];
for(let i=0;i<4;i++){
 const b=Buffer.alloc(262144,i+1);
 const id=sha(b);
 const put=await call('runner_dataset_put',{expected_sha256:id,base64:b.toString('base64')});
 assert.equal(put.dataset_id,id);
 refs.push({name:'part'+i,dataset_id:id,offset:0,length:b.length,sha256:id});
}
const checks=[];
let serial=0;
async function execute(tool,args,label,{state='succeeded',guest=1}={}){
 const request_id='named-io-'+(++serial),pre=starts;
 const q=await call(tool,{request_id,...args});assert.equal(q.state,'queued',JSON.stringify(q));
 const receipt=await call('runner_request_receipt',{request_id,expected_fingerprint:q.execution_manifest.request_fingerprint});
 assert.equal(receipt.job_id,q.job_id);
 await call('runner_continue',{job_id:q.job_id});
 const r=await call('runner_result',{job_id:q.job_id});
 assert.equal(r.state,state,JSON.stringify(r));assert.equal(r.stop_observed,true);
 assert.equal(starts-pre,guest);
 assert.deepEqual(await call('runner_result',{job_id:q.job_id}),r);assert.equal(starts-pre,guest);
 const record={kind:'case',name:label,request_id,job_id:r.job_id,attempt_id:r.attempt_id,manifest:r.execution_manifest,state:r.state,result:r.result??null,error:r.error??null,guest_starts:starts-pre};
 checks.push(record);console.log(JSON.stringify(record));return r;
}
const cap2=await call('runner_capabilities',{});assert.equal(cap2.named_inputs.total_bytes,1048576);assert.equal(cap2.binary_output_limit.max_bytes,262144);
const big=await execute('runner_submit_site_wasi',{
 code:"import os,numpy as np\ns=0\nfor i in range(4):\n with open('/work/input-part%d.bin'%i,'rb') as f: a=np.frombuffer(f.read(),dtype=np.uint8)\n assert a.size==262144 and (a==i+1).all();s+=int(a.sum())\nassert s==2621440\nos.write(int(os.environ['L1_ARTIFACT_FD']),bytes(range(256))*1024)\nprint(s)",
 inputs:{datasets:refs,artifact:'binary',artifact_limit:262144,retain_result:true}
},'four-ranges-1MiB-output-256KiB');
assert.equal(big.result.stdout,'2621440\n');assert.equal(big.result.binary_artifact.bytes,262144);
assert.equal(big.execution_manifest.artifact.max_bytes,262144);
assert.deepEqual(big.execution_manifest.datasets,refs.map(f=>({name:f.name,dataset_id:f.dataset_id,offset_bytes:f.offset,length_bytes:f.length,sha256:f.sha256})));
const m=big.result.binary_artifact;
const chunks=[];
for(let offset=0;offset<m.bytes;offset+=8192){
 const r=await call('runner_binary_read',{job_id:big.job_id,offset,length:8192});
 assert.equal(r.offset,offset);assert.equal(r.sha256,m.sha256);
 const b=Buffer.from(r.base64,'base64');assert.equal(b.length,8192);assert.equal(sha(b),r.chunk_sha256);chunks.push(b);
}
const all=Buffer.concat(chunks);
assert.equal(sha(all),m.sha256);
assert.deepEqual(all,Buffer.from(Array.from({length:262144},(_,i)=>i%256)));
console.log(JSON.stringify({kind:'binary_full_readback',bytes:all.length,sha256:sha(all),chunks:chunks.length,pass:true}));
const range=all.subarray(253,513);
const use=await execute('runner_submit_site_wasi',{code:"with open('/work/input-window.bin','rb') as f: b=f.read()\nassert len(b)==260 and list(b[:4])==[253,254,255,0] and b[-1]==0\ntry:\n open('/work/input-window.bin','wb')\nexcept OSError: pass\nelse: raise AssertionError('writable')\nprint('range ok')",
 inputs:{datasets:[{name:'window',dataset_id:m.dataset_id,offset:253,length:range.length,sha256:sha(range)}]}},'partial-range-read-only');
assert.equal(use.result.stdout,'range ok\n');
const first=refs[0];
const bad={...first,sha256:'0'.repeat(64)};
const mismatch=await execute('runner_submit_site_wasi',{code:"print('must not execute')",inputs:{datasets:[bad],retain_result:true}},'digest-mismatch-before-guest',{state:'failed',guest:0});
assert.equal(mismatch.error,'dataset_range_mismatch');
const pre=starts;
for(const [name,inputs] of [
 ['duplicate',{datasets:[first,first]}],
 ['bad-name',{datasets:[{...first,name:'../bad'}]}],
 ['too-many',{datasets:[...refs,{...first,name:'fifth'}]}],
 ['overflow',{datasets:[{...first,offset:Number.MAX_SAFE_INTEGER,length:2}]}],
 ['missing-digest',{datasets:[{name:'a',dataset_id:first.dataset_id,offset:0,length:1}]}],
 ['png-limit',{artifact:'png',artifact_limit:262144}],
 ['large-limit',{artifact:'binary',artifact_limit:262145}],
]){
 const r=await call('runner_submit_site_wasi',{request_id:'bad-'+name,code:'print(1)',inputs});
 assert.ok(['invalid_named_inputs','invalid_input'].includes(r.code),JSON.stringify(r));
}
const invalidRange=await call('runner_submit_site_wasi',{request_id:'invalid-range',code:'print(1)',inputs:{datasets:[{...first,offset:1}]}});
assert.equal(invalidRange.code,'invalid_dataset_range');
const missing=await call('runner_submit_site_wasi',{request_id:'missing-data',code:'print(1)',inputs:{datasets:[{...first,dataset_id:'0'.repeat(64)}]}});
assert.equal(missing.code,'dataset_not_found');
const mixed=await call('runner_dataset_run',{request_id:'legacy-mixed',code:'print(1)',dataset_id:first.dataset_id,offset:0,length:1,inputs:{datasets:[first]}});
assert.equal(mixed.code,'invalid_named_inputs');assert.equal(starts,pre);
const limit=await execute('runner_submit_site_wasi',{code:"import os\nos.write(int(os.environ['L1_ARTIFACT_FD']),b'z'*262145)",inputs:{artifact:'binary',artifact_limit:262144}},'large-output-overflow',{state:'failed'});
assert.equal(limit.error,'artifact_too_large');assert.equal(limit.result.binary_artifact,undefined);
const defaultLimit=await execute('runner_submit_site_wasi',{code:"import os\nos.write(int(os.environ['L1_ARTIFACT_FD']),b'z'*65537)",inputs:{artifact:'binary'}},'legacy-binary-default',{state:'failed'});
assert.equal(defaultLimit.error,'artifact_too_large');
const a=Buffer.from('1,2,3'),b=Buffer.from('4,5,6');
const put=async x=>{const id=sha(x);assert.equal((await call('runner_dataset_put',{base64:x.toString('base64'),expected_sha256:id})).dataset_id,id);return id};
const aId=await put(a),bId=await put(b);
const p=await put(readFileSync(resolve(dirname(casesPath),'named-project.zip')));
const cases=JSON.parse(readFileSync(casesPath,'utf8'));
const depCase=cases.find(x=>x.name==='dataset-patsy');
const ids=[];for(const path of depCase.bundles)ids.push(await put(readFileSync(resolve(dirname(casesPath),path))));
const proj=await execute('runner_project_run',{project_id:p,entry_module:'main',inputs:{dependency_ids:ids,datasets:[{name:'x',dataset_id:aId,offset:0,length:a.length,sha256:aId},{name:'y',dataset_id:bId,offset:0,length:b.length,sha256:bId}]}},'project-dependencies-two-inputs');
assert.equal(proj.result.stdout,'9\n');
const isolation=await execute('runner_submit_site_wasi',{code:"try:\n open('/work/input-part0.bin','rb')\nexcept OSError: print('isolated')\nelse: raise AssertionError('leaked')"},'no-cross-job-input');
assert.equal(isolation.result.stdout,'isolated\n');
console.log(JSON.stringify({kind:'summary',cases:checks.length,failures:0,invalid_requests_rejected:10,full_output_bytes:all.length,guest_start_on_bad_digest:0}));
