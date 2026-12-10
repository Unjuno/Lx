import assert from 'node:assert/strict';
import worker from './worker.mjs';
const rows=new Map(), env={PROBE_LOG:{
 async put(k,v){rows.set(k,v);},async get(k){return rows.has(k)?{json:async()=>JSON.parse(rows.get(k))}:null;}
}};
const id='d26c07ef';
const call=(name,arguments0,signal)=>worker.fetch(new Request('https://example.net/mcp',{
method:'POST', signal, body:JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/call',params:{name,arguments:arguments0}})}),env).then(r=>r.json());
const ctl=new AbortController();
const job=call('disconnect_probe',{probe_id:id},ctl.signal);
for(let i=0;i<20&&!rows.size;i++)await new Promise(r=>setTimeout(r,5));
assert.equal((await call('disconnect_probe_status',{probe_id:id})).result.structuredContent.phase,'started');
ctl.abort();
const res=await job;
assert.equal(res.result.structuredContent.phase,'abort_observed');
assert.equal((await call('disconnect_probe_status',{probe_id:id})).result.structuredContent.abort_observed,true);
console.log('Control path persists start and observes client abort in the test runtime.');
