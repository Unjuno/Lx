import assert from 'node:assert/strict';
import {readFileSync,openSync,closeSync,writeFileSync,fsyncSync,existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const {researchCall}=await import(pathToFileURL(resolve(process.argv[2],'research-runner.mjs')).href);
const m=new Map();let seq=0,calls=0;
const b={put:async(k,body,{onlyIf}={})=>{
 const old=m.get(k);
 if(onlyIf?.has('If-None-Match')&&old||onlyIf?.has('If-Match')&&onlyIf.get('If-Match')!==('"'+old?.etag+'"'))return null;
 const x={body,etag:String(++seq)};m.set(k,x);return x;
},get:async k=>{const x=m.get(k);return !x?null:typeof x.body==='string'?{etag:x.etag,json:async()=>JSON.parse(x.body)}:{size:x.body.byteLength,body:new Response(x.body).body};}};
const mode=process.argv[4];
const hash=x=>createHash('sha256').update(x).digest('hex');
const call=(name,args)=>researchCall(b,name,args,null,p=>{
 assert.equal(mode,'--start');
 assert.equal(name,'runner_continue');
 assert.equal(++calls,1);
 assert.equal(hash(p.code),q.execution_manifest.source_sha256);
 assert.equal(hash(p.projectFiles[0].data),expected.request.project_id);
 return run(p.code,{...p.inputs,projectFiles:p.projectFiles});
});
let run;

const kind=process.argv[3];
assert.ok(['displaced'].includes(kind));
const expected=JSON.parse(readFileSync(kind+'.json','utf8'));
const dataset=await call('runner_dataset_put',{base64:readFileSync(kind+'.zip').toString('base64')});
assert.equal(dataset.dataset_id,expected.request.project_id);
const q=await call('runner_project_run',expected.request);
assert.equal(q.state,'queued',JSON.stringify(q));
assert.deepEqual(q.execution_manifest.project,{
 project_id:expected.request.project_id,entry_module:'main',argv:[expected.model_sha256]});
assert.equal(q.execution_manifest.limits.fuel,650000000);
assert.equal(q.execution_manifest.limits.guest_linear_memory_bytes,100663296);
const last=await call('runner_result',{job_id:q.job_id});
assert.equal(last.job_id,q.job_id);
assert.equal(last.state,'queued');
assert.equal(calls,0);
const admitted={kind,request:expected,submission:q,read_only:last,guest_calls:calls};
const [loader,nativeFile,zipFile,journal]=process.argv.slice(5);
function json(name,v){
 const fd=openSync(resolve(journal,name),'wx',0o600);
 try{writeFileSync(fd,JSON.stringify(v)+'\n');fsyncSync(fd)}finally{closeSync(fd)}
 const dir=openSync(journal,'r');try{fsyncSync(dir)}finally{closeSync(dir)}
}
assert.ok(!existsSync(resolve(journal,'start.json'))&&!existsSync(resolve(journal,'terminal.json')));
const pin=(p,h)=>{const x=readFileSync(p);assert.equal(hash(x),h);return x};
pin(resolve(loader,'site-wasi-runtime.mjs'),'4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5');
const native=pin(nativeFile,'9aad004e94bcf47c9b199ccfce0a3d4afb146efcf3ecb2549d4b1b8e5e9c29a7');
const zip=pin(zipFile,'9a9c86ea397a92cfd71cf67d1561a2e8b2aa1d3a2ed6d9b0fa549e1918c7a36a');
const nativeModule=new WebAssembly.Module(native);
assert.equal(WebAssembly.Module.imports(nativeModule).length,43);
assert.ok(WebAssembly.Module.imports(nativeModule).every(x=>x.module==='wasi_snapshot_preview1'));
assert.ok(WebAssembly.Module.exports(nativeModule).some(x=>x.name==='__l1_remaining'&&x.kind==='global'));
assert.equal(q.execution_manifest.limits.guest_linear_memory_bytes,100663296);
assert.equal(q.execution_manifest.limits.fuel,650000000);
if(mode==='--inspect'){console.log(JSON.stringify({...admitted,wasm_sha256:hash(native),zip_sha256:hash(zip),guest_executed:false}));process.exit(0)}
assert.equal(mode,'--start');
const {createWasiRunner}=await import(pathToFileURL(resolve(loader,'site-wasi-runtime.mjs')).href);
run=createWasiRunner(nativeModule,zip,new Uint8Array(0),Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]));
json('start.json',admitted);
const continued=await call('runner_continue',{job_id:q.job_id});
const one=await call('runner_result',{job_id:q.job_id});
const two=await call('runner_result',{job_id:q.job_id});
assert.deepEqual(one,two);
const terminal={continued,result:one,guest_calls:calls,stop_observed:['succeeded','failed'].includes(one.state)};
json('terminal.json',terminal);
console.log(JSON.stringify(terminal));
assert.equal(calls,1);assert.equal(one.state,'succeeded');

