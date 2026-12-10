import assert from 'node:assert/strict';
import {researchCall} from './research-runner.mjs';
const kv=new Map();let seq=0,knownStops=0,inject=true;
const newConnection=()=>({
 get:async(k)=>{const x=kv.get(k);return x?{etag:x.etag,json:async()=>JSON.parse(x.data)}:null;},
 put:async(k,data,{onlyIf})=>{
  if(inject&&k.endsWith('/state.json')&&JSON.parse(data).active===null){inject=false;throw Error('simulated publish interrupted after receipt');}
  const v=kv.get(k);
  if(onlyIf.has('If-None-Match')&&v||onlyIf.has('If-Match')&&onlyIf.get('If-Match')!==('"'+v?.etag+'"'))return null;
  const x={etag:String(++seq),data};kv.set(k,x);return x;
 }
});
const call=(tool,args)=>researchCall(newConnection(),tool,args,null,()=>{knownStops++;return {exit_code:0,stdout:'17\n'};});
const req=await call('runner_submit_site_wasi',{request_id:'receipt-recover',code:'print(17)'});
const id={job_id:req.job_id};
assert.equal((await call('runner_continue',id)).code,'storage_or_runtime_error');
assert.equal((await call('runner_result',id)).state,'running');
assert.equal(knownStops,1);
assert.equal((await call('runner_continue',id)).state,'succeeded');
const final=await call('runner_result',id);
assert.equal(final.result.stdout,'17\n');assert.equal(final.stop_observed,true);
assert.equal(knownStops,1);
console.log('Durable terminal result recovered from new request; guest was not run again');
