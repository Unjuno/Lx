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
assert.ok(['open','bell'].includes(kind));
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
if(mode!=='--start'){console.log(JSON.stringify(admitted));process.exit(0)}
const [loader,candidate,journal]=process.argv.slice(5);
function json(name,v){
 const fd=openSync(resolve(journal,name),'wx',0o600);
 try{writeFileSync(fd,JSON.stringify(v)+'\n');fsyncSync(fd)}finally{closeSync(fd)}
 const dir=openSync(journal,'r');try{fsyncSync(dir)}finally{closeSync(dir)}
}
assert.ok(!existsSync(resolve(journal,'start.json'))&&!existsSync(resolve(journal,'terminal.json')));
const pin=(p,h)=>{const x=readFileSync(p);assert.equal(hash(x),h);return x};
pin(resolve(loader,'site-wasi-runtime.mjs'),'4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5');
const native=pin(resolve(candidate,'python315-metered.wasm'),'4e94f643108ba34ce178f537d92e162ce48127c73aeeed778060d236cffd33d8');
const zip=pin(resolve(candidate,'python315.zip'),'015998040bc0fa04e259d960812dc31cb192aeaf7fdc8a71985e36038220dabf');
const {createWasiRunner}=await import(pathToFileURL(resolve(loader,'site-wasi-runtime.mjs')).href);
run=createWasiRunner(new WebAssembly.Module(native),zip,new Uint8Array(0),Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]));
json('start.json',admitted);
const continued=await call('runner_continue',{job_id:q.job_id});
const one=await call('runner_result',{job_id:q.job_id});
const two=await call('runner_result',{job_id:q.job_id});
assert.deepEqual(one,two);
const terminal={continued,result:one,guest_calls:calls,stop_observed:['succeeded','failed'].includes(one.state)};
json('terminal.json',terminal);
console.log(JSON.stringify(terminal));
assert.equal(calls,1);assert.equal(one.state,'succeeded');

