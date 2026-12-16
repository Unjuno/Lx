// One exact ordinary LX call; default remains zero-instance inspection.
import assert from 'node:assert/strict';
import {readFileSync,existsSync,openSync,closeSync,writeFileSync,fsyncSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const [worker,wasi,mode,journal]=process.argv.slice(2);
assert.ok(mode==='--inspect'||mode==='--start');
const {researchCall}=await import(pathToFileURL(resolve(worker,"research-runner.mjs")).href);
const H=b=>createHash("sha256").update(b).digest("hex");
const pin=(path,sha)=>{const b=readFileSync(path);assert.equal(H(b),sha);return b;};
const native=pin(resolve(wasi,"python315-metered.wasm"),"fc6351db24627f44399f1565612c1ee4438c9241468026a4c73372dfb347a096");
const stdlib=pin(resolve(wasi,"python315.zip"),"ecb7536bb21eaab4a11e80769e33ee4a91b891d0a6e666db33e51cfadb02f1db");
pin(resolve(wasi,"site-wasi-runtime.mjs"),"d000e0e974afead7125cbe76add16d98d147260ebcd7d2fd5c8b19a30ee4dbe9");
const abi=new WebAssembly.Module(native);
assert.equal(WebAssembly.Module.imports(abi).length,42);
assert.ok(WebAssembly.Module.imports(abi).every(x=>x.module==="wasi_snapshot_preview1"&&x.kind==="function"));
assert.ok(WebAssembly.Module.exports(abi).some(x=>x.name==="__l1_remaining"&&x.kind==="global"));
const deps=pin("dependencies.zip","03eae70e883ce797a009e48ca7211bd50b29570018e46b1ffead528e193c0a4e");
const project=pin("elastic.zip","d24c69896bb788093b926bde57ae0a4da809649c919cb938aa46bdb665b76633");
const model=pin("model.json","27cdc2f402bf2056f9de9ae9630a10338d2dc486d6bffbbfbaa6860725aba86e");
const m=new Map();let seq=0,attempts=0;
const storage={put:async(k,body,{onlyIf}={})=>{
 const old=m.get(k);
 if(onlyIf?.has('If-None-Match')&&old||onlyIf?.has('If-Match')&&onlyIf.get('If-Match')!==('"'+old?.etag+'"'))return null;
 const x={body,etag:String(++seq)};m.set(k,x);return x;
},get:async k=>{const x=m.get(k);return !x?null:typeof x.body==='string'?{etag:x.etag,json:async()=>JSON.parse(x.body)}:{size:x.body.byteLength,body:new Response(x.body).body};}};
let run;
const call=(name,args)=>researchCall(storage,name,args,null,p=>{
 assert.equal(mode,'--start');
 assert.equal(name,'runner_continue');
 assert.equal(++attempts,1);
 assert.equal(H(p.code),manifest.source_sha256);
 assert.deepEqual(p.projectFiles.map(x=>[x.name,H(x.data)]),[
  ['project.zip',H(project)],['dependencies.zip',H(deps)]]);
 return run(p.code,{...p.inputs,projectFiles:p.projectFiles});
});
const upload=async b=>{
 const t=await call("runner_dataset_put",{base64:b.toString("base64")});
 assert.equal(t.dataset_id,H(b));return t.dataset_id;
};
const request={request_id:"skfem-affine-plane-strain-scoped",project_id:await upload(project),
 dependency_id:await upload(deps),entry_module:"main",argv:[H(model)]};
const q=await call("runner_project_run",request);
assert.equal(q.state,"queued",JSON.stringify(q));
const manifest=q.execution_manifest;
assert.deepEqual(manifest.project,{project_id:request.project_id,dependency_id:request.dependency_id,entry_module:"main",argv:request.argv});
assert.equal(manifest.limits.fuel,650000000);assert.equal(manifest.limits.guest_linear_memory_bytes,100663296);
const readback=await call("runner_result",{job_id:q.job_id});
assert.equal(readback.job_id,q.job_id);assert.equal(readback.state,"queued");
assert.equal(attempts,0);
const admission={request,submission:q,readback,guest_calls:attempts,guest_executed:false};
assert.equal(manifest.request_fingerprint,"40185f07d8f48f1d625f704eed288d2687bb1422853158119b3a258151cdf7ec");
if(mode==='--inspect'){console.log(JSON.stringify(admission));process.exit(0);}
assert.ok(journal&&!existsSync(resolve(journal,"start.json"))&&!existsSync(resolve(journal,"terminal.json")));
const {createWasiRunner}=await import(pathToFileURL(resolve(wasi,"site-wasi-runtime.mjs")).href);
run=createWasiRunner(abi,stdlib);
function record(name,obj){
 const fd=openSync(resolve(journal,name),"wx",0o600);
 try{writeFileSync(fd,JSON.stringify(obj)+"\n");fsyncSync(fd)}finally{closeSync(fd)}
 const dir=openSync(journal,'r');try{fsyncSync(dir)}finally{closeSync(dir)}
}
record("start.json",admission);
const continued=await call('runner_continue',{job_id:q.job_id});
const one=await call('runner_result',{job_id:q.job_id});
const two=await call('runner_result',{job_id:q.job_id});
const stopped=['succeeded','failed'].includes(one.state)&&one.stop_observed===true;
record("terminal.json",{continued,result:one,readback_equal:JSON.stringify(one)===JSON.stringify(two),guest_calls:attempts,stop_observed:stopped});
assert.equal(attempts,1);assert.deepEqual(one,two);assert.ok(stopped);assert.equal(one.state,'succeeded');
