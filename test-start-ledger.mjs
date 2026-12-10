import assert from 'node:assert/strict';
import {researchCall} from './research-runner.mjs';
let row,tag=0,starts=0;const durable=new Map();
const b={get:async key=>{
 const v=key.endsWith('/state.json')?row:durable.get(key);return v?{etag:v.etag,json:async()=>JSON.parse(v.body)}:null;
},put:async(key,body,{onlyIf})=>{
 if(!key.endsWith('/state.json')){if(durable.has(key))return null;const next={etag:String(++tag),body};durable.set(key,next);return next;}
 if(onlyIf.has('If-None-Match')&&row||onlyIf.has('If-Match')&&onlyIf.get('If-Match')!==('"'+row?.etag+'"'))return null;
 row={etag:String(++tag),body};return row;
}};
let signal,unblock;
const entering=new Promise(r=>signal=r),wait=new Promise(r=>unblock=r);
const call=(method,params)=>researchCall(b,method,params,null,async()=>{
 const x=JSON.parse(row.body).active;
 assert.equal(x.state,'running');assert.ok(x.attempt_id&&x.start_committed_at);
 starts++;signal();await wait;return {exit_code:0,stdout:'7\n'};
});
const spec={request_id:'durable',code:'print(7)'};
const [a,c]=await Promise.all([call('runner_submit_site_wasi',spec),call('runner_submit_site_wasi',spec)]);
assert.equal(a.job_id,c.job_id);
const j={job_id:a.job_id};
const running=call('runner_continue',j);
await entering;
let st=JSON.parse(row.body);st.active.lease_until=0;row.body=JSON.stringify(st);
const observed=await call('runner_continue',j);
assert.equal(observed.state,'recovery_required');
assert.equal((await call('runner_submit_site_wasi',{...spec,request_id:'next'})).active_state,'recovery_required');
assert.equal(starts,1);
unblock();assert.equal((await running).state,'succeeded');
st=JSON.parse(row.body);st.past=[];row.body=JSON.stringify(st); // Result retention simulated; receipt persists.
const original=await call('runner_submit_site_wasi',spec);
assert.equal(original.job_id,j.job_id);assert.equal(original.state,'result_not_retained');assert.equal(starts,1);
assert.equal((await call('runner_submit_site_wasi',{...spec,code:'print(8)'})).code,'idempotency_conflict');
assert.equal((await call('runner_result',j)).state,'result_not_retained');
console.log('Concurrent submit, durable pre-start claim, fail-closed slot, late result and retention-proof receipt passed');
