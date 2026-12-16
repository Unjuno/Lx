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
const {recoverOriginal}=await import('./client.mjs');
const checkout=resolve(process.argv[2]);
const {l1ProjectProgram}=await import(pathToFileURL(resolve(checkout,'project-bundle.mjs')).href);
const {createHash}=await import('node:crypto');
const h=x=>createHash('sha256').update(x).digest('hex');
const fixture=JSON.parse(readFileSync('../project-entry/open.json','utf8'));
const p=fixture.request;
const project={project_id:p.project_id,entry_module:p.entry_module,argv:p.argv};
const expected={request_id:p.request_id,project_id:p.project_id,entry_module:p.entry_module,argv:p.argv,
 runtime_build:'local-development',source_sha256:h(l1ProjectProgram(project)),
 expected_fingerprint:h(JSON.stringify({code:l1ProjectProgram(project),inputs:{},language:'site-wasi-python',project}))};
const call=(name,args)=>researchCall(b,name,args,null,()=>{
 calls++;
 return {exit_code:0,stdout:'SYNTHETIC NO GUEST\n',stderr:'',termination:null};
});
await call('runner_dataset_put',{base64:readFileSync('../project-entry/open.zip').toString('base64')});
let submitCount=0;
async function dropResponse(){
 submitCount++;
 const q=await call('runner_project_run',p);
 assert.equal(q.state,'queued'); // Test-side instrumentation; never delivered to recovery client.
 throw Error('simulated transport drop after commit');
}
await assert.rejects(dropResponse,/transport drop/);
const ledger=()=>JSON.parse(m.get('research-runner/v1/state.json').body);
const readOnlyReceipt=args=>call('runner_request_receipt',args);
const read=async(name,args)=>{
 assert.ok(['runner_request_receipt','runner_result'].includes(name));
 return name==='runner_request_receipt'?readOnlyReceipt(args):call(name,args);
};
assert.equal((await recoverOriginal(read,expected)).code,'original_queued');
assert.equal(calls,0);
assert.equal((await recoverOriginal(read,{...expected,request_id:'missing'})).code,'receipt_missing_or_mismatched');
assert.equal((await recoverOriginal(read,{...expected,expected_fingerprint:'1'.repeat(64)})).code,'receipt_missing_or_mismatched');
assert.equal((await recoverOriginal(read,{...expected,project_id:'1'.repeat(64)})).code,'result_identity_mismatch');
const original=await readOnlyReceipt({request_id:expected.request_id,expected_fingerprint:expected.expected_fingerprint});
// Explicit test-side continuation of the original QUEUED job, never issued by recovery code.
const completion=await call('runner_continue',{job_id:original.job_id});
assert.equal(completion.state,'succeeded');
const change=async(n,args)=>{
 const r=await read(n,args);
 return n==='runner_result'?{...r,state:'recovery_required',stop_observed:false,recovery_reason:'stop_not_confirmed'}:r;
};
const uncertain=await recoverOriginal(change,expected);
assert.equal(uncertain.code,'stop_unknown');
assert.equal(uncertain.hold_slot,true);
assert.equal((await recoverOriginal(read,{...expected,runtime_build:'wrong'})).code,'runtime_identity_mismatch');
assert.equal((await recoverOriginal(read,{...expected,source_sha256:'1'.repeat(64)})).code,'runtime_identity_mismatch');
assert.equal((await recoverOriginal(read,{...expected,argv:['other']})).code,'result_identity_mismatch');
assert.equal((await recoverOriginal(read,{...expected,dependency_id:'1'.repeat(64)})).code,'result_identity_mismatch');
const old=async(n,args)=>{
 const value=await read(n,args);
 return n==='runner_request_receipt'?{...value,state:'result_not_retained'}:value;
};
assert.equal((await recoverOriginal(old,expected)).code,'result_not_retained');
const before=JSON.stringify([...m]);
const first=await recoverOriginal(read,expected),second=await recoverOriginal(read,expected);
assert.deepEqual(first,second);
assert.equal(first.ok,true);
assert.equal(first.job_id,original.job_id);
assert.equal(first.fingerprint,expected.expected_fingerprint);
assert.equal(first.attempt_id,completion.attempt_id);
const wrongAttempt=async(n,args)=>{
 const raw=await read(n,args);
 return n==='runner_request_receipt'?{...raw,attempt_id:'0'.repeat(32)}:raw;
};
assert.equal((await recoverOriginal(wrongAttempt,expected)).code,'result_unresolved');
assert.equal(JSON.stringify([...m]),before);
assert.equal(submitCount,1);assert.equal(calls,1);
assert.equal([...m.keys()].filter(k=>k.startsWith('research-runner/v1/terminal/')).length,1);
console.log(JSON.stringify({status:'reusable_client_test_pass',receipt_handler:'published v62 patch applied to pinned local project worker',project_id:p.project_id,fingerprint:first.fingerprint,
 submit_calls:submitCount,worker_claims:calls,real_guest_calls:0,read_only_recoveries:2,refused:['missing','fingerprint','project','unknown_stop','attempt','runtime_build','source_sha256','argv','dependency','retention']}));
