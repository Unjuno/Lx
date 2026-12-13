// Offline local Worker + real CPython/WASI integration. No network or Sites calls.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,createReadStream} from 'node:fs';
import {resolve,dirname,join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {Readable} from 'node:stream';
import {performance} from 'node:perf_hooks';

const [rootArg, casesArg] = process.argv.slice(2);
if (!rootArg || !casesArg) throw Error('usage: node verify_wasi.mjs RESTORED_DIR CASES_JSON');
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
const cases=JSON.parse(readFileSync(casesPath,'utf8'));
let failures=0,i=0;
for(const c of cases){
 const dependency_ids=[];
 for(const file of c.bundles??[]){
  const bytes=readFileSync(resolve(dirname(casesPath),file));
  const id=sha(bytes);
  const put=await call('runner_dataset_put',{expected_sha256:id,base64:bytes.toString('base64')});
  assert.equal(put.dataset_id,id,JSON.stringify(put));
  dependency_ids.push(id);
 }
 const request_id='local-wheel-'+(++i);
 const before=starts;
 let submit;
 if(c.dataset!==undefined){
  const data=Buffer.from(c.dataset,'utf8'),dataset_id=sha(data);
  const stored=await call('runner_dataset_put',{base64:data.toString('base64'),expected_sha256:dataset_id});
  assert.equal(stored.dataset_id,dataset_id);
  submit=await call('runner_dataset_run',{request_id,code:c.code,dataset_id,offset:0,length:data.length,...(dependency_ids.length?{inputs:{dependency_ids}}:{})});
 }else{
  submit=await call('runner_submit_site_wasi',{request_id,code:c.code,...(dependency_ids.length?{inputs:{dependency_ids}}:{})});
 }
 assert.equal(submit.state,'queued',JSON.stringify(submit));
 const m=submit.execution_manifest;
 assert.equal(m.runtime_build,build);assert.equal(m.source_sha256,sha(c.code));
 assert.deepEqual(m.dependency_ids??[],dependency_ids);
 const receipt=await call('runner_request_receipt',{request_id,expected_fingerprint:m.request_fingerprint});
 assert.equal(receipt.job_id,submit.job_id);assert.equal(starts,before);
 await call('runner_continue',{job_id:submit.job_id});
 const reply=await call('runner_result',{job_id:submit.job_id});
 const after=await call('runner_request_receipt',{request_id,expected_fingerprint:m.request_fingerprint});
 const again=await call('runner_result',{job_id:submit.job_id});
 assert.deepEqual(again,reply);assert.equal(starts,before+1);
 assert.equal(after.attempt_id,reply.attempt_id);assert.equal(after.stop_observed,true);
 assert.equal(reply.stop_observed,true);
 const r=reply.result??{};
 const success=reply.state==='succeeded'&&r.exit_code===0&&r.stdout_truncated===false&&r.stderr_truncated===false;
 const ok=c.expected_error?reply.state==='failed'&&(String(reply.error)+String(r.stderr)).includes(c.expected_error):success&&(c.expected_stdout===undefined||r.stdout===c.expected_stdout);
 if(!ok)failures++;
 console.log(JSON.stringify({kind:'case',name:c.name,pass:ok,state:reply.state,
  source_sha256:m.source_sha256,dependency_ids,job_id:reply.job_id,attempt_id:reply.attempt_id,
  request_fingerprint:m.request_fingerprint,stop_observed:reply.stop_observed,
  exit_code:r.exit_code??null,termination:r.termination??null,stdout:r.stdout??null,stderr:r.stderr??null,
  fuel_used:r.fuel_used??null,guest_elapsed_ms:Math.round(elapsed*10)/10,
  ...(reply.error?{error:reply.error}:{}),guest_starts:starts-before}));
 global.gc?.();
}
console.log(JSON.stringify({kind:'summary',cases:cases.length,failures}));
process.exitCode=failures?1:0;
