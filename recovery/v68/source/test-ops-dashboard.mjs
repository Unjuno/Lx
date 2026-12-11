import assert from 'node:assert/strict';
import {lxOpsSnapshot,lxOpsExport} from './ops-dashboard.mjs';
const now=1000000000;
const state={
 active:{id:'abc',state:'running',lease_until:now-1,submitted_at:now-4000,attempt_id:'hidden'},
 past:[
 {id:'def',state:'succeeded',finished_at:now-1,started_at:now-2,stop_observed:true,language:'site-wasi-python',
 execution_manifest:{runtime_build:'a'.repeat(64),source_sha256:'hidden-source'},result:{exit_code:0,stdout:'PRIVATE_OUTPUT',fuel_used:250}},
 {id:'ghi',state:'failed',finished_at:now-15,stop_observed:true,error:'PRIVATE_ERROR',result:{stderr:'PRIVATE_TRACE',exit_code:1,stdout_truncated:true}},
 {id:'expired',state:'succeeded',finished_at:now-86400000,result:{stdout:'PRIVATE_EXPIRED'}}],
 requests:[{request_id:'secret',fingerprint:'secret'}]
};
const s=lxOpsSnapshot(state,now,86400000,'b'.repeat(64));
assert.equal(s.slot,'recovery_required');assert.equal(s.recent.length,2);assert.equal(s.recent[0].duration_ms,1);
assert.equal(s.recent[0].capture,'unknown');assert.equal(s.recent[1].capture,'truncated');
assert.equal(s.recent[0].output_record,'retained');
assert.equal(lxOpsSnapshot({active:null,past:[]},now,86400000,'b'.repeat(64)).slot,'idle');
const data=lxOpsExport(s);
assert.equal(data.schema,'lx.ops.export.v1');
assert.equal(data.jobs.length,3);
assert.equal(Object.hasOwn(data.jobs[1],'id'),false);
const out=JSON.stringify(data);
for(const x of ['PRIVATE_','hidden-source','request_id','fingerprint','attempt_id','expired']) assert(!out.includes(x),x);
assert(!JSON.stringify(s).includes('PRIVATE_'));
console.log('dashboard metadata only; held slot, expiry, result capture, and export allowlist passed');
