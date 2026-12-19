import assert from "node:assert/strict";
import fs from "node:fs";
import crypto from "node:crypto";
import path from "node:path";
import {execFileSync} from "node:child_process";
import {pathToFileURL} from "node:url";

const ref="685e18134ccd34147fe5642e724baf42fcde4b73";
const expectedLabel="08ec5f41e0b16f93dea6e54ca09d8927d490da8d43c7c63b470d25090e5a183e";
const expectedZip="0666e8abfd6e47612e336355d1ae6687899b5bd1c572d9a3f7ab9f1e9b1df4a2";
const expectedFp="bfeb5063430310a9d266360a3f82eaf512b85bff491b452ff6401d0b8c44ac72";
const sha=x=>crypto.createHash("sha256").update(x).digest("hex");
const id=x=>typeof x==="string"&&/^[0-9a-f]{32}$/.test(x);
const src=["research-runner.mjs","numeric.mjs","l1-script.mjs","multipart-probe.mjs","runner-diagnostics.mjs","transfer-session.mjs","project-bundle.mjs",
 "vendor/stablelib/binary.mjs","vendor/stablelib/int.mjs","vendor/stablelib/sha256.mjs","vendor/stablelib/wipe.mjs"];
const [mode,...args]=process.argv.slice(2);
const prefix=(mode==="--verify-saved"?args[0]:args[2])??"";
assert(/^[a-z0-9-]{1,50}$/.test(prefix),"invalid fresh local prefix");
const startName=prefix+".started.json", savedName=prefix+".terminal.json";
if(mode==="--verify-saved"){
 assert.equal(args.length,1);
 const sr=fs.readFileSync(startName), lr=fs.readFileSync(savedName);
 const s=JSON.parse(sr), t=JSON.parse(lr);
 assert.equal(s.schema,"lx.v71-local-mock-receipt-start/v1"); assert.equal(t.schema,"lx.v71-local-mock-receipt-result/v1");
 assert.equal(t.start_file_sha256,sha(sr));
 assert.equal(t.source_commit,s.source_commit); assert.equal(t.source_commit,ref);assert.equal(s.mock_runtime_build_label,expectedLabel);
 assert.equal(t.project_sha256,expectedZip);assert.equal(s.project_sha256,expectedZip);
 assert.equal(s.project_bytes,4346);assert.equal(t.project_bytes,4346);assert.equal(t.request_fingerprint,expectedFp);
 assert.equal(s.request_id,t.request_id);
 assert.equal(s.options.retain_result,true);
 assert.equal(s.source_checks.length,src.length);
 for(const [i,x] of s.source_checks.entries()){assert.equal(x.path,src[i]);assert(/^[0-9a-f]{64}$/.test(x.sha256));}
 for(const [k,w] of Object.entries({submissions:1,claims:1,terminals:1,archives:1,real_wasi_guests:0,external_calls:0,readback_storage_writes:0,replay_submissions:0,archive_reads:2,simulated_elapsed_hours:72,dispatches_from_reads:0})){
  assert.equal(t[k],w,k);
 }
 assert.equal(t.dropped_ack,true);assert.equal(t.queued_readback.state,"queued");
 assert.equal(t.queued_readback.request_id,s.request_id);
 assert.equal(t.queued_readback.request_fingerprint,expectedFp);
 assert.equal(t.queued_readback.dispatch,"not_requested");
 assert.equal(t.queued_readback.stop_observed,undefined);
 const ar=t.archived_receipt;
 assert.equal(ar.request_id,s.request_id);assert.equal(ar.request_fingerprint,expectedFp);
 assert.equal(ar.job_id,t.queued_readback.job_id);assert.equal(ar.job_id,t.job_id);
 assert.equal(ar.attempt_id,t.attempt_id);assert(id(t.job_id)&&id(t.attempt_id));
 assert.equal(ar.stop_observed,true);assert.equal(ar.dispatch,"not_requested");
 assert.equal(t.exit_code,0);
 assert.equal(t.only_fixture_executor_stdout,"SYNTHETIC_STUB_NO_WASI\n");
 assert.equal(t.stdout_sha256,sha(t.only_fixture_executor_stdout));
 assert.equal(t.manifest.project.project_id,expectedZip);assert.equal(t.manifest.runtime_build,expectedLabel);
 assert.equal(t.manifest.result_retention,"archived");assert.equal(t.manifest.request_fingerprint,expectedFp);
 assert.equal(t.ordinary_result_hash,t.archived_result_hash);
 assert.equal(t.missing_terminal_refusal,"storage_or_runtime_error");
 assert.equal(t.wrong_fingerprint_refusal,"receipt_fingerprint_mismatch");
 console.log(JSON.stringify({source:ref,archive_reads:2,simulated_elapsed_hours:72,executed_guests:0,
   stored_scope:t.scope,stored_result_sha256:sha(lr)}));
 process.exit(0);
}
assert.equal(mode,"--run-mock");
assert.equal(args.length,3);
const [sourceDir,projectZip]=args;
assert(!fs.existsSync(startName)&&!fs.existsSync(savedName),"started or completed trial: do not replay");
const env={...process.env,GIT_NO_LAZY_FETCH:"1",GIT_TERMINAL_PROMPT:"0",GIT_OPTIONAL_LOCKS:"0"};
const dir=path.resolve(sourceDir);
const source_checks=src.map(p=>{
 const local=fs.readFileSync(path.join(dir,p));
 const original=execFileSync("git",["--no-pager","-c","protocol.allow=never","-C",dir,"show",ref+":"+p],{env});
 assert.deepEqual(local,original,p);
 return {path:p,sha256:sha(local)};
});
const directoryToURL=f=>pathToFileURL(path.join(dir,f)).href;
globalThis.l1BuildRuntimeDigest=expectedLabel;
const {researchCall}=await import(directoryToURL("research-runner.mjs"));
const {l1ProjectProgram}=await import(directoryToURL("project-bundle.mjs"));
const raw=fs.readFileSync(projectZip);
assert.equal(sha(raw),expectedZip);assert.equal(raw.length,4346);
const zip={bytes:raw.length,project_id:expectedZip,base64:raw.toString("base64")};
const now=Date.now();let elapsed=0;
Date.now=()=>now+elapsed;
let starts=0,prohibited=0,submissions=0,claims=0,terminals=0,durables=0;
globalThis.fetch=()=>{prohibited++;throw Error("network prohibited");};
globalThis.WebAssembly=new Proxy({},{get(){prohibited++;throw Error("guest prohibited");}});
const opts={retain_result:true};
const project={project_id:zip.project_id,entry_module:"lx_integration_entry",argv:[]};
const request={request_id:"offline-v71-r2-ack-"+prefix,...project,inputs:opts};
const code=l1ProjectProgram(project);
const fp=sha(JSON.stringify({code,inputs:opts,language:"site-wasi-python",project}));
assert.equal(fp,expectedFp);
const started=JSON.stringify({schema:"lx.v71-local-mock-receipt-start/v1",
 source_commit:ref,source_checks,project_sha256:expectedZip,project_bytes:zip.bytes,request_id:request.request_id,
 options:opts,mock_runtime_build_label:expectedLabel,utc:new Date().toISOString()})+"\n";
fs.writeFileSync(startName,started,{flag:"wx"});
const rrkey='research-runner/v1/state.json';
const entries=new Map();let seq=0,writes=0,dispatchCalls=0;
const bucket={
 put:async(k,body,{onlyIf}={})=>{
  const old=entries.get(k);
  if((onlyIf?.has("If-None-Match")&&old)||(onlyIf?.has("If-Match")&&onlyIf.get("If-Match")!=='"'+old?.etag+'"'))return null;
  if(k===rrkey){
   const a=JSON.parse(body).active;
   if(a?.state==="queued")submissions++;
   if(a?.state==="running")claims++;
  }else if(k.includes("/terminal/"))terminals++;else if(k.includes("/archived-result/"))durables++;
  writes++;
  const x={body,etag:String(++seq)};entries.set(k,x);return x;
 },
 get:async k=>{const x=entries.get(k);if(!x)return null;return typeof x.body==="string"?{etag:x.etag,json:async()=>JSON.parse(x.body)}:{size:x.body.byteLength,body:new Response(x.body).body};},
};
const stubbedGuest=program=>{
 starts++;
 assert.equal(program.language,"site-wasi-python");assert.equal(program.inputs.retain_result,true);
 assert.equal(program.projectFiles.length,1);const f=program.projectFiles[0];
 assert.equal(f.name,"project.zip");assert.equal(sha(f.data),zip.project_id);
 return {exit_code:0,stdout:"SYNTHETIC_STUB_NO_WASI\n",stderr:"",stdout_truncated:false,stderr_truncated:false,termination:null};
};
const call=(name,args,ctx=null)=>researchCall(bucket,name,args,ctx,stubbedGuest);
const view=(name,args)=>call(name,args,{waitUntil:()=>{dispatchCalls++;throw Error("read cannot dispatch");}});
const readonly=()=>JSON.stringify([...entries].map(([k,v])=>[k,v.etag,typeof v.body==="string"?v.body:sha(v.body)]));
assert.deepEqual(await call("runner_dataset_put",{base64:zip.base64,expected_sha256:zip.project_id}),{dataset_id:zip.project_id,bytes:4346,status:"created"});
await assert.rejects(async()=>{
 const q=await call("runner_project_run",request);
 assert.equal(q.state,"queued");
 assert.equal(q.execution_manifest.request_fingerprint,fp);
 assert.equal(q.execution_manifest.runtime_build,expectedLabel);
 assert.equal(q.execution_manifest.result_retention,"archived");
 throw Error("isolated mock transport drop after durable ACK");
},/drop after durable ACK/);
const beforeFirst=readonly();
const q0=await view("runner_request_receipt",{request_id:request.request_id,expected_fingerprint:fp});
assert.equal(q0.state,"queued");assert.equal(q0.dispatch,"not_requested");assert.equal(q0.attempt_id,undefined);assert.equal(q0.stop_observed,undefined);
const wrong=await view("runner_request_receipt",{request_id:request.request_id,expected_fingerprint:"0".repeat(64)});
assert.deepEqual(wrong,{code:"receipt_fingerprint_mismatch",safe_to_retry:false});
assert.equal(readonly(),beforeFirst);
assert.equal(starts,0);
// Only the authorized in-memory fixture explicitly claims its known job.
// No receipt client path calls continue or any submit.
const done=await call("runner_continue",{job_id:q0.job_id});
assert.equal(done.state,"succeeded");assert.equal(done.stop_observed,true);
assert.equal(submissions,1);assert.equal(claims,1);assert.equal(terminals,1);assert.equal(durables,1);assert.equal(starts,1);
const immediate=await view("runner_result",{job_id:q0.job_id});
assert.equal(immediate.execution_manifest.result_retention,"archived");
elapsed=3*86400000;
const beforeArchiveReads=readonly(), w=writes;
const a=await view("runner_request_receipt",{request_id:request.request_id,expected_fingerprint:fp});
const b=await view("runner_result",{job_id:a.job_id}),c=await view("runner_result",{job_id:a.job_id});
assert.deepEqual(b,c);assert.deepEqual(b,immediate);assert.equal(a.attempt_id,b.attempt_id);
assert.equal(b.result.stdout,"SYNTHETIC_STUB_NO_WASI\n");assert.equal(a.stop_observed,true);
assert.equal(readonly(),beforeArchiveReads);assert.equal(writes,w);
const savedTerminal=[...entries.keys()].find(k=>k.includes("/terminal/"));entries.delete(savedTerminal);
const refused=await view("runner_result",{job_id:a.job_id});
assert.equal(refused.code,"storage_or_runtime_error");
assert.equal(submissions,1);assert.equal(claims,1);assert.equal(terminals,1);assert.equal(durables,1);assert.equal(starts,1);assert.equal(writes,w);
assert.equal(prohibited,0);assert.equal(dispatchCalls,0);

const evidence={
 schema:"lx.v71-local-mock-receipt-result/v1",
 scope:"unbundled v71 exact source, mock storage, mock label and stubbed callback; no guest, actual Site, or deployment proof",
 start_file_sha256:sha(started), source_commit:ref, project_sha256:expectedZip, project_bytes:zip.bytes,
 request_id:request.request_id,request_fingerprint:fp,dropped_ack:true,queued_readback:q0,archived_receipt:a,
 job_id:b.job_id,attempt_id:b.attempt_id,exit_code:b.result.exit_code,manifest:b.execution_manifest,
 only_fixture_executor_stdout:b.result.stdout,stdout_sha256:sha(b.result.stdout),
 ordinary_result_hash:sha(JSON.stringify(immediate)),archived_result_hash:sha(JSON.stringify(b)),
 submissions,claims,terminals,archives:durables,archive_reads:2,simulated_elapsed_hours:72,real_wasi_guests:0,
 external_calls:prohibited,readback_storage_writes:writes-w,replay_submissions:submissions-1,
 dispatches_from_reads:dispatchCalls,wrong_fingerprint_refusal:wrong.code,missing_terminal_refusal:refused.code,utc:new Date().toISOString()
};
fs.writeFileSync(savedName,JSON.stringify(evidence,null,2)+"\n",{flag:"wx"});
console.log(JSON.stringify({source:ref,fixture:expectedZip,controls:[wrong.code,refused.code],archive_reads:2,real_wasi_guests:0,state:"local mock receipt PASS",utc:evidence.utc}));
