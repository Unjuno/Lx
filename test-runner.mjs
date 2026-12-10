import assert from 'node:assert/strict';
import worker from './worker.mjs';
class Bucket {
 constructor(){this.rows=new Map();this.n=0;}
 async get(key){const o=this.rows.get(key);return o?{etag:o.etag,json:async()=>JSON.parse(o.data)}:null;}
 async put(key,data,{onlyIf}){
  const o=this.rows.get(key);
  if(onlyIf.has('If-None-Match')&&o||onlyIf.has('If-Match')&&onlyIf.get('If-Match')!=='"'+o?.etag+'"')return null;
  const next={data,etag:String(++this.n)};this.rows.set(key,next);return next;
 }
}
const env={PROBE_LOG:new Bucket()};
const invoke=async (name,args,ctx)=>{
 const r=await worker.fetch(new Request('https://l1.test/mcp',{method:'POST',body:JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/call',params:{name,arguments:args}})}),env,ctx);
 return (await r.json()).result?.structuredContent;
};
const start={request_id:'q-1',code:'return dot(x,x);',inputs:{x:[1,2,3]}};
const p=await invoke('runner_submit',start);
assert.ok(p,'runner MCP tool must be connected');
assert.equal(p.state,'queued');assert.equal(p.dispatch,'resume_required');
assert.equal((await invoke('runner_submit',{...start,request_id:'q-2'})).code,'busy');
assert.equal((await invoke('runner_submit',start)).job_id,p.job_id);
assert.equal((await invoke('runner_submit',{...start,code:'return 3;'})).code,'idempotency_conflict');
assert.equal((await invoke('runner_result',{job_id:p.job_id})).state,'queued');
assert.equal((await invoke('runner_continue',{job_id:p.job_id})).state,'succeeded');
assert.equal((await invoke('runner_result',{job_id:p.job_id})).result.value,14);
const pending=[];
const ctx={waitUntil(p){pending.push(p)}};
const q=await invoke('runner_submit',{...start,request_id:'q-2',code:'return sum(x);'},ctx);
assert.equal(q.dispatch,'wait_until');assert.equal(q.state,'queued');assert.equal(pending.length,1);
await Promise.all(pending);
assert.equal((await invoke('runner_result',{job_id:q.job_id})).result.value,6);
const bad=await invoke('runner_submit',{request_id:'q-3',code:'return process.exit(0);'});
assert.equal((await invoke('runner_continue',{job_id:bad.job_id})).state,'failed');
assert.equal((await invoke('runner_status',{job_id:bad.job_id})).error,'unsupported_or_invalid_program');
assert.equal((await invoke('runner_status',{job_id:'typo'})).code,'invalid_job_id');
const [l,r]=await Promise.all([invoke('runner_submit',{...start,request_id:'left'}),invoke('runner_submit',{...start,request_id:'right'})]);
assert.equal([l,r].filter(x=>x.state==='queued').length,1);
assert.equal([l,r].filter(x=>x.code==='busy').length,1);
console.log('Single slot, persisted results, bounded waitUntil, explicit recovery, idempotency and unsupported-code rejection passed');
const held=[l,r].find(x=>x.state==='queued');
await invoke('runner_continue',{job_id:held.job_id});
const custom=await invoke('runner_submit',{request_id:'custom-v1',language:'l1-script',code:'(set t 0) (for i 0 4 (set t (+ t i))) (print t) (return t)'});
assert.equal((await invoke('runner_continue',{job_id:custom.job_id})).state,'succeeded');
const result=await invoke('runner_result',{job_id:custom.job_id});
assert.deepEqual(result.result.stdout,['6']);assert.equal(result.result.exit_code,0);
const ci=await invoke('runner_submit',{request_id:'assert-fail',language:'l1-script',code:'(assert false) (return 0)'});
assert.equal((await invoke('runner_continue',{job_id:ci.job_id})).state,'failed');
assert.equal((await invoke('runner_result',{job_id:ci.job_id})).result.exit_code,1);
const python=await invoke('runner_submit',{request_id:'python-1',language:'python',code:'print(42)'},ctx);
assert.equal(python.dispatch,'external_python_runner');
assert.equal((await invoke('runner_continue',{job_id:python.job_id})).code,'external_python_runner_required');
const lane={job_id:python.job_id};
const lease=await invoke('runner_claim_python',lane);
assert.equal(lease.state,'running');
assert.equal(lease.code,'print(42)');
assert.equal((await invoke('runner_claim_python',lane)).state,'running');
assert.equal((await invoke('runner_finish_python',{...lane,lease:'0'.repeat(32),exit_code:0,stdout:'42\n',stderr:''})).code,'invalid_lease');
assert.equal((await invoke('runner_finish_python',{...lane,lease:lease.lease,exit_code:0,stdout:'42\n',stderr:''})).state,'succeeded');
assert.deepEqual((await invoke('runner_result',lane)).result,{language:'python',stdout:'42\n',stderr:'',exit_code:0,executor:'external_python',runtime:'cpython'});
assert.equal((await invoke('runner_status',lane)).code,undefined);
assert.equal((await invoke('runner_next_python',{})).state,'idle');
const queued=await invoke('runner_submit',{request_id:'python-next',language:'python',code:'print(1)'});
assert.equal((await invoke('runner_next_python',{})).job_id,queued.job_id);
