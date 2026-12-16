import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const {researchCall}=await import(pathToFileURL(resolve(process.argv[2],'research-runner.mjs')).href);
const m=new Map();let seq=0,calls=0;
const b={put:async(k,body,{onlyIf}={})=>{
 const old=m.get(k);
 if(onlyIf?.has('If-None-Match')&&old||onlyIf?.has('If-Match')&&onlyIf.get('If-Match')!==('"'+old?.etag+'"'))return null;
 const x={body,etag:String(++seq)};m.set(k,x);return x;
},get:async k=>{const x=m.get(k);return !x?null:typeof x.body==='string'?{etag:x.etag,json:async()=>JSON.parse(x.body)}:{size:x.body.byteLength,body:new Response(x.body).body};}};
const call=(name,args)=>researchCall(b,name,args,null,()=>{calls++;throw Error('not_admitted_to_execute')});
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
console.log(JSON.stringify({kind,request:expected,submission:q,read_only:last,guest_calls:calls}));
