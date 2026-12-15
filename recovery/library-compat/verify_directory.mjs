// Offline local Worker + real CPython/WASI integration. No network or Sites calls.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,createReadStream} from 'node:fs';
import {resolve,dirname,join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {Readable} from 'node:stream';
import {performance} from 'node:perf_hooks';

const [rootArg, casesArg] = process.argv.slice(2);
if (!rootArg || !casesArg) throw Error('usage: node verify_directory.mjs RESTORED_DIR CASES_JSON');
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
const {researchCall,l1TransferRawPut}=await import('data:text/javascript;base64,'+Buffer.from(prepared).toString('base64'));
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
 async put(k,data,{onlyIf,sha256}={}){
  const old=memory.get(k);
  if(onlyIf?.has('If-None-Match')&&old||onlyIf?.has('If-Match')&&onlyIf.get('If-Match')!=='"'+old?.etag+'"')return null;
  if(data instanceof ReadableStream)data=Buffer.from(await new Response(data).arrayBuffer());
  if(sha256&&sha(data)!==sha256)throw Error('checksum');
  const o={data,etag:String(++tag),size:data.length};memory.set(k,o);return o;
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
// Local raw transfer emulation uses only synthetic secrets and mock storage.
crypto.DigestStream=DigestStream;
globalThis.FixedLengthStream=class{
 constructor(n){let count=0;const stream=new TransformStream({transform(x,c){count+=x.length;if(count>n)throw Error('length');c.enqueue(x)},flush(){assert.equal(count,n)}});this.readable=stream.readable;this.writable=stream.writable}
};
let transfers=0;
async function register(bytes){
 const id=sha(bytes);
 if(bytes.length<=262144){
  const r=await call('runner_dataset_put',{expected_sha256:id,base64:bytes.toString('base64')});
  assert.equal(r.dataset_id,id,JSON.stringify(r));
 }else{
  const key='1'.repeat(64),request_id='directory-transfer-'+(++transfers);
  const q=await call('runner_transfer_stream_start',{request_id,bytes:bytes.length,sha256:id,key_sha256:sha(key)});
  assert.equal(q.transport,'raw',JSON.stringify(q));
  for(let offset=0;offset<bytes.length;offset+=1048576){
   const data=bytes.subarray(offset,offset+1048576);
   const req=new Request('https://example.invalid/api/dataset-chunk/'+q.upload_id+'/'+offset,{method:'PUT',headers:{'content-type':'application/octet-stream','x-l1-upload-key':key,'x-l1-chunk-sha256':sha(data)},body:new Uint8Array(data)});
   const r=await l1TransferRawPut(bucket,req,q.upload_id,offset);
   assert.equal(r.status,200,JSON.stringify(r));assert.equal(r.confirmed_offset,offset+data.length);
  }
  const r=await call('runner_transfer_finish',{upload_id:q.upload_id});
  assert.equal(r.dataset_id,id,JSON.stringify(r));
 }
 assert.deepEqual(Buffer.from(memory.get('research-runner/v1/datasets/'+id).data),bytes);
 return id;
}
let i=0,failed=0;
async function execute(label,code,inputs,expected='succeeded',expectedStarts=1,tool='runner_submit_site_wasi',extra={}){
 const rid='directory-local-'+(++i),before=starts;
 const q=await call(tool,{request_id:rid,code,inputs,...extra});
 assert.equal(q.state,'queued',JSON.stringify(q));
 const m=q.execution_manifest;
 assert.equal(m.directory_dependency_id,inputs.directory_dependency_id);
 const rec=await call('runner_request_receipt',{request_id:rid,expected_fingerprint:m.request_fingerprint});
 assert.equal(rec.job_id,q.job_id);assert.equal(starts,before);
 await call('runner_continue',{job_id:q.job_id});
 const r=await call('runner_result',{job_id:q.job_id});
 assert.equal(r.stop_observed,true);assert.equal(starts-before,expectedStarts);
 assert.deepEqual(await call('runner_result',{job_id:q.job_id}),r);
 const same=await call('runner_request_receipt',{request_id:rid});
 assert.equal(same.attempt_id,r.attempt_id);
 if(expected!==null)assert.equal(r.state,expected,JSON.stringify(r));
 console.log(JSON.stringify({kind:'case',name:label,job_id:r.job_id,attempt_id:r.attempt_id,manifest:r.execution_manifest,state:r.state,result:r.result??null,error:r.error??null,guest_starts:starts-before}));
 return r;
}
const cap2=await call('runner_capabilities',{});
assert.equal(cap2.directory_dependencies.container_bytes,2097152);
const cases=JSON.parse(readFileSync(casesPath,'utf8'));
for(const c of cases){
 const raw=readFileSync(resolve(dirname(casesPath),c.directory));assert.equal(sha(raw),c.sha256);assert.equal(raw.length,c.bytes);
 const directory_dependency_id=await register(raw);
 const dependency_ids=[];for(const p of c.bundles)dependency_ids.push(await register(readFileSync(resolve(dirname(casesPath),p))));
 const r=await execute(c.name,c.code,{directory_dependency_id,dependency_ids,retain_result:true},null);
 const pass=r.state==='succeeded'&&r.result.exit_code===0&&r.result.stdout===c.expected_stdout&&r.result.stdout_truncated===false&&r.result.stderr_truncated===false;
 if(!pass)failed++;
 console.log(JSON.stringify({kind:'library_verdict',name:c.name,pass,bytes:raw.length,sha256:directory_dependency_id,stdout:r.result?.stdout??null,stderr:r.result?.stderr??null}));
 global.gc?.();
}
const fixture=readFileSync(resolve(dirname(casesPath),'fixture.lxdir')),id=await register(fixture);
const r=await execute('readonly-files',"from pathlib import Path\nimport demo\np=Path(demo.__file__).parent/'data.dat'\nassert demo.VALUE==42 and p.read_text()=='42\\n'\ntry: p.write_text('bad')\nexcept OSError: pass\nelse: raise AssertionError('write allowed')\nprint('readonly ok')",{directory_dependency_id:id});
assert.equal(r.result.stdout,'readonly ok\n');
const data=Buffer.from('7'),dataId=await register(data);
const combined=await execute('directory-named-input',"import demo\nwith open('/work/input-n.bin') as f: v=int(f.read())\nassert v+demo.VALUE==49\nprint('combined ok')",{directory_dependency_id:id,datasets:[{name:'n',dataset_id:dataId,offset:0,length:1,sha256:dataId}]});
assert.equal(combined.result.stdout,'combined ok\n');
const no=await execute('next-job-isolated',"from pathlib import Path\nassert not Path('/lx-deps/demo/data.dat').exists()\nprint('isolated')",{});
assert.equal(no.result.stdout,'isolated\n');
const broken=Buffer.from(fixture);broken[0]=0;
const badId=await register(broken);
const bad=await execute('invalid-container',"print('not reached')",{directory_dependency_id:badId},'failed',0);assert.equal(bad.error,'directory_bundle_format');
const key='research-runner/v1/datasets/'+id,original=memory.get(key);
memory.set(key,{...original,data:broken});
const corrupted=await execute('corrupted-object',"print('not reached')",{directory_dependency_id:id},'failed',0);assert.equal(corrupted.error,'directory_bundle_integrity');
memory.set(key,original);
const before=starts;
for(const inputs of [{directory_dependency_id:'not-hash'},{directory_dependency_id:id,dependency_ids:[id]},{directory_dependency_id:id,dependency_ids:['1'.repeat(64),'2'.repeat(64),'3'.repeat(64)]}]){
 const v=await call('runner_submit_site_wasi',{request_id:'invalid-'+(++i),code:'print(1)',inputs});assert.equal(v.code,'invalid_dependency_ids');
}
assert.equal(starts,before);
console.log(JSON.stringify({kind:'summary',libraries:cases.length,library_failures:failed,contract_cases:5,invalid_admission_rejected:3,raw_transfers:transfers,contract_failures:0}));
process.exitCode=failed?1:0;
