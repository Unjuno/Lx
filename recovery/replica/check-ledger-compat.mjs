import assert from 'node:assert/strict';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

// Run against local source folders only. Every R2 record below is synthetic;
// no Site credentials, network, hosted data, or Python runner are used.
if (process.argv.length !== 4) {
 console.error('Usage: node check-ledger-compat.mjs OLD_CHECKOUT CANDIDATE_CHECKOUT');
 process.exit(2);
}
const load = folder => import(pathToFileURL(resolve(folder, 'research-runner.mjs')));
const {researchCall: oldCall} = await load(process.argv[2]);
const {researchCall: newCall, researchTools} = await load(process.argv[3]);
const objects=new Map();let writes=0,starts=0;
const bucket={async get(k){const o=objects.get(k);return o?{etag:o.etag,json:async()=>JSON.parse(o.data)}:null},async put(k,data,o){const pre=objects.get(k), c=o?.onlyIf;
 if(c?.has('If-Match')&&c.get('If-Match')!=='"'+pre?.etag+'"' || c?.has('If-None-Match')&&pre)return null;
 const n={etag:String(++writes),data};objects.set(k,n);return n;}};
const request={request_id:'canonical_compat_smoke',code:'print(25)'};
const exec=async()=>{starts++;return {exit_code:0,stdout:'25\n',stderr:''};};
const accepted=await oldCall(bucket,'runner_submit_site_wasi',request,undefined,exec);
assert.equal(accepted.state,'queued');
const done=await oldCall(bucket,'runner_continue',{job_id:accepted.job_id},undefined,exec);
assert.equal(done.state,'succeeded');
const pending=await oldCall(bucket,'runner_submit_site_wasi',{request_id:'canonical_compat_queued',code:'print(5)'},undefined,exec);
assert.equal(pending.state,'queued');
const after=()=>JSON.stringify([...objects.entries()]);
const initial=after(),before=writes;
const noWork=()=>{throw Error('readback must not dispatch');};
const read=async(name,params)=>newCall(bucket,name,params,{waitUntil:noWork},noWork);
const names=researchTools.map(t=>t.name);
assert.ok(names.includes('runner_request_receipt'));
const lookup={request_id:request.request_id,expected_fingerprint:accepted.execution_manifest.request_fingerprint};
const receipt=await read('runner_request_receipt',lookup);
const status=await read('runner_status',{job_id:accepted.job_id});
const beforeResult=await oldCall(bucket,'runner_result',{job_id:accepted.job_id});
const result=await read('runner_result',{job_id:accepted.job_id});
for(const q of [receipt,status,result]){
 assert.equal(q.job_id,accepted.job_id);assert.equal(q.attempt_id,done.attempt_id);
 assert.equal(q.state,'succeeded');assert.equal(q.stop_observed,true);
}
assert.deepEqual(result.result,beforeResult.result);
const queued=await read('runner_request_receipt',{request_id:'canonical_compat_queued'});
assert.equal(queued.job_id,pending.job_id);assert.equal(queued.state,'queued');
assert.equal(after(),initial);assert.equal(writes,before);assert.equal(starts,1);
console.log(JSON.stringify({oldLedgerKeys:[...objects.keys()],terminalStatus:status.state,terminalResultMatch:true,queuedStatus:queued.state,writesOnRead:0,startsOnRead:0}));
