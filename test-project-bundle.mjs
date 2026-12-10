import assert from 'node:assert/strict';
import fs from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {researchCall} from './research-runner.mjs';
import {createWasiRunner} from './fixtures/site-wasi/site-wasi-runtime.mjs';
const g=n=>fs.readFileSync(new URL('./fixtures/site-wasi/'+n,import.meta.url));
const run=createWasiRunner(new WebAssembly.Module(g('python315-metered.wasm')),gunzipSync(g('research-integrated.zip.gz')));
const storage=new Map();let i=0;
const b={put:async(k,body,{onlyIf}={})=>{
 const old=storage.get(k);
 if(onlyIf?.has('If-None-Match')&&old||onlyIf?.has('If-Match')&&onlyIf.get('If-Match')!==('"'+old?.etag+'"'))return null;
 const x={body,etag:String(++i)};storage.set(k,x);return x;
},get:async k=>{const x=storage.get(k);return !x?null:typeof x.body==='string'?{etag:x.etag,json:async()=>JSON.parse(x.body)}:{size:x.body.byteLength,body:new Response(x.body).body};}};
const call=(name,a)=>researchCall(b,name,a,null,p=>run(p.code,{...p.inputs,projectFiles:p.projectFiles}));
const put=async n=>(await call('runner_dataset_put',{base64:fs.readFileSync(process.argv[2]+'/'+n).toString('base64')})).dataset_id;
const main=await put('project.zip'),depA=await put('dep-a.zip'),depB=await put('dep-b.zip'),bad=await put('bad.zip');
async function execute(id,dep,name){
 const q=await call('runner_project_run',{request_id:name,project_id:id,dependency_id:dep,entry_module:'main',argv:['4']});
 assert.equal(q.execution_manifest?.project?.dependency_id,dep,JSON.stringify(q));
 await call('runner_continue',{job_id:q.job_id});
 return call('runner_result',{job_id:q.job_id});
}
const a=await execute(main,depA,'a'),z=await execute(main,depB,'b');
assert.equal(a.result.stdout,'9\n',JSON.stringify(a));
assert.equal(z.result.stdout,'13\n',JSON.stringify(z));
assert.match((await execute(bad,depA,'bad')).result.stderr,/bundle_duplicate_or_traversal/);
console.log('DEFLATE project and dependency ZIPs: 9 and 13 from two dependency IDs without redeploy; traversal blocked');
