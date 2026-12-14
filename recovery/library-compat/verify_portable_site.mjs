// Offline local Worker + real CPython/WASI integration. No network or Sites calls.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,createReadStream} from 'node:fs';
import {resolve,dirname,join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {Readable} from 'node:stream';
import {performance} from 'node:perf_hooks';

const [rootArg, casesArg] = process.argv.slice(2);
if (!rootArg || !casesArg) throw Error('usage: node verify_portable_site.mjs RESTORED_DIR CASES_JSON');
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
// All requests are produced by the portable local-test journal, not remote endpoints.
const cases=JSON.parse(readFileSync(casesPath,'utf8'));
for(const c of cases){
 const before=starts, a=c.reservation;
 assert.equal(a.state,'reserved');assert.equal(a.origin,'https://example.invalid/mcp');
 assert.equal(a.tool,'runner_submit_site_wasi');
 for(const f of c.fixtures){
  const data=Buffer.from(f.base64,'base64');assert.equal(sha(data),f.dataset_id);
  const put=await call('runner_dataset_put',{base64:f.base64,expected_sha256:f.dataset_id});
  assert.equal(put.dataset_id,f.dataset_id);
 }
 const q=await call(a.tool,a.arguments);
 assert.equal(q.state,'queued',JSON.stringify(q));assert.equal(q.execution_manifest.request_fingerprint,a.expected_fingerprint);
 assert.equal(starts,before);
 const accepted=await call('runner_request_receipt',{request_id:a.arguments.request_id,expected_fingerprint:a.expected_fingerprint});
 assert.equal(accepted.job_id,q.job_id);
 await call('runner_continue',{job_id:q.job_id});
 const result=await call('runner_result',{job_id:q.job_id});
 assert.equal(result.state,c.expected_state,JSON.stringify(result));
 assert.equal(result.stop_observed,true);assert.equal(starts-before,1);
 const receipt=await call('runner_request_receipt',{request_id:a.arguments.request_id,expected_fingerprint:a.expected_fingerprint});
 assert.equal(receipt.job_id,result.job_id);assert.equal(receipt.attempt_id,result.attempt_id);
 assert.deepEqual(await call('runner_result',{job_id:q.job_id}),result);
 assert.equal(starts-before,1);
 const outputs={};
 if(c.expected_state==='succeeded'){
  for(const m of result.result.binary_outputs??[]){
   const chunks=[];
   for(let offset=0;offset<m.bytes;offset+=8192){
    const length=Math.min(8192,m.bytes-offset);
    const chunk=await call('runner_output_read',{job_id:result.job_id,name:m.name,offset,length});
    assert.equal(chunk.job_id,result.job_id);assert.equal(chunk.attempt_id,result.attempt_id);
    assert.equal(chunk.name,m.name);assert.equal(chunk.sha256,m.sha256);
    assert.equal(chunk.offset,offset);assert.equal(chunk.length,length);
    const data=Buffer.from(chunk.base64,'base64');
    assert.equal(data.length,length);assert.equal(sha(data),chunk.chunk_sha256);chunks.push(data);
   }
   const raw=Buffer.concat(chunks);assert.equal(raw.length,m.bytes);assert.equal(sha(raw),m.sha256);
   outputs[m.name]=raw.toString('base64');
  }
  assert.deepEqual(outputs,c.expected_outputs);
 }else{
  assert.equal(result.result.binary_outputs,undefined);
 }
 assert.equal(starts-before,1);
 console.log(JSON.stringify({kind:'case',name:c.name,origin:a.origin,receipt,result,outputs,guest_starts:starts-before,repeat_extra_starts:0}));
}
console.log(JSON.stringify({kind:'summary',cases:cases.length,failures:0,guest_starts:starts,hosted_calls:0}));
