import assert from "node:assert/strict";
import fs from "node:fs";
import {createHash} from "node:crypto";
import {gunzipSync} from "node:zlib";
import {performance} from "node:perf_hooks";
import path from "node:path";
import {pathToFileURL} from "node:url";
const sha=b=>createHash("sha256").update(b).digest("hex"), cwd=process.cwd();
const [mode,site,dist,attempt]=process.argv.slice(2);
const read=f=>fs.readFileSync(path.resolve(cwd,f));
const expected={records:100000,chunks:13,sum:100000*99999/2};
const oracle=t=>{
 assert(Buffer.byteLength(t)<=256);
 const q=JSON.parse(t);
 assert.deepEqual(Object.keys(q).sort(),["case","chunks","dask","numpy","platform","records","sum"]);
 assert.equal(q.case,"dask");assert.equal(q.dask,"2025.5.1");
 for(const k of Object.keys(expected))assert.equal(q[k],expected[k],k);
 return {...expected,dask:q.dask,numpy:q.numpy,platform:q.platform};
};
if(mode==="--verify-saved"){
 const t=JSON.parse(read(attempt+".terminal.json"));
 assert.equal(sha(t.stdout),t.stdout_sha256);
 assert.equal(sha(read(attempt+".started.json")),t.start_sha256);
 assert.equal(t.real_wasi_guests,1);assert.equal(t.stop_observed,true);
 if(t.state==="succeeded"){assert.equal(t.exit_code,0);assert.deepEqual(oracle(t.stdout),t.oracle);
  assert.equal(t.same_after_simulated_expiry,true);assert.equal(t.readonly_writes,0);}
 console.log(JSON.stringify({mode,state:t.state,saved_only:true,numerical:t.oracle,guests_started:0}));
 process.exit(0);
}
assert.equal(mode,"--run");assert(/^[a-z0-9-]{1,55}$/.test(attempt));
const prep="prepared-r2";
const baseline={
 project:"71d785bbcb83d698a56b9b8e7fb2853d704af8e25df454c57b54a37950688d55",
 directory_dependency:"65caef52738e6bae38406b6b68e7629d84ba5cb97ffbe8f6d9ed82fa1c42e1a0",
 small_dependency_a:"a642b4cc79b7265014555c963ad11a404378dac32a274db0e1c134c18fff71d0",
 small_dependency_b:"bb419ca856b196202df94e4f6a8f6596150aaf5b012eeec4a8f710de18e60b73",
 module:"03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652",
 stdlib:"b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1",
 loader:"2bf406022e920be4e1ff72c6e8ae0edfd14808e1cba5fd07499b344ff575c880",
 source:"570943835c17cf577b6be6a818dca82b9f8255cdc027fec1128763004d96d66c",
};
for(const f of [attempt+".started.json",attempt+".terminal.json"])assert(!fs.existsSync(f),"never replay a prior attempt");
const packages={};
for(const k of ["project","directory_dependency","small_dependency_a","small_dependency_b"]){
 packages[k]=read(prep+"/"+k+".bin");assert.equal(sha(packages[k]),baseline[k],k);
}
const entry="lx_original_dask_sync", sourcePath=path.resolve(site,"research-runner.mjs"),
 loaderPath=path.resolve(dist,"site-wasi-runtime.mjs");
const moduleBytes=fs.readFileSync(path.resolve(dist,"python315-metered.wasm"));
const stdlib=gunzipSync(fs.readFileSync(path.resolve(site,"fixtures/site-wasi/research-integrated.zip.gz")));
assert.equal(sha(moduleBytes),baseline.module);assert.equal(sha(stdlib),baseline.stdlib);
assert.equal(sha(fs.readFileSync(loaderPath)),baseline.loader);assert.equal(sha(fs.readFileSync(sourcePath)),baseline.source);
const shim=["debug.js","fd.js","fs_mem.js","fs_opfs.js","index.js","strace.js","tsconfig.tsbuildinfo","wasi.js","wasi_defs.js"];
assert.equal(sha(JSON.stringify(shim.map(n=>[n,sha(fs.readFileSync(path.resolve(dist,"shim/dist",n)))]))),"699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9");
const {l1DirectoryFiles}=await import(pathToFileURL(path.resolve(site,"project-bundle.mjs")));
assert.equal(l1DirectoryFiles(packages.directory_dependency).length,145);
const {archiveSpec}=await import(pathToFileURL(path.resolve(dist,"archive-spec.mjs")));
const placeholders=Object.fromEntries(Object.keys(archiveSpec.paths).map(p=>[p,[0,0]]));
assert.equal(Object.keys(placeholders).length,204);
const {createWasiRunner}=await import(pathToFileURL(loaderPath));
const {researchCall}=await import(pathToFileURL(sourcePath));
globalThis.fetch=()=>{throw Error("unavailable: offline only");};
const guest=createWasiRunner(new WebAssembly.Module(moduleBytes),stdlib,new Uint8Array(),placeholders);
const request_id="offline-dask-original-"+attempt;
const opts={fuel:650000000,retain_result:true,directory_dependency_id:baseline.directory_dependency,
            dependency_ids:[baseline.small_dependency_a,baseline.small_dependency_b]};
const ledger=new Map();
let writes=0,claims=0,callbacks=0,terminals=0,archives=0,real=0,readonly=false,readonlyWrites=0,vmWall=0;
const conn=()=>({
 head:async k=>{const q=ledger.get(k);return q?{etag:q.etag,size:q.body.length}:null;},
 get:async k=>{const q=ledger.get(k);if(!q)return null;return {etag:q.etag,size:q.body.length,body:new Response(q.body).body,
  json:async()=>JSON.parse(q.body.toString()),arrayBuffer:async()=>Uint8Array.from(q.body).buffer};},
 put:async(k,b,{onlyIf}={})=>{
  if(readonly){readonlyWrites++;throw Error("readback tried write");}
  const prev=ledger.get(k),match=onlyIf?.get("If-Match"),missing=onlyIf?.get("If-None-Match");
  if(match&&match!=='"'+prev?.etag+'"'||missing==="*"&&prev)return null;
  const body=typeof b==="string"?Buffer.from(b):Buffer.from(b);
  if(k.endsWith("/state.json")&&JSON.parse(body)?.active?.state==="running"&&prev&&JSON.parse(prev.body)?.active?.state==="queued")claims++;
  if(k.includes("/terminal/"))terminals++;
  if(k.includes("/archived-result/"))archives++;
  const record={body,etag:String(++writes)};ledger.set(k,record);return {...record,size:body.length};
 },
});
const call=(name,args,ctx)=>researchCall(conn(),name,args,ctx,p=>{
 real++;
 const begin=performance.now(),out=guest(p.code,{...p.inputs,workspaceFiles:p.workspaceFiles,datasetBytes:p.datasetBytes,datasetFiles:p.datasetFiles,
   projectFiles:p.projectFiles,dependencyFiles:p.dependencyFiles,directoryFiles:p.directoryFiles,dependencyBootstrap:p.dependencyBootstrap});
 vmWall=performance.now()-begin;return out;
});
await conn().put("research-runner/v1/datasets/"+baseline.directory_dependency,packages.directory_dependency);
for(const k of ["project","small_dependency_a","small_dependency_b"]){
 const reg=await call("runner_dataset_put",{base64:packages[k].toString("base64"),expected_sha256:baseline[k]});
 assert.equal(reg.dataset_id,baseline[k]);
}
const started=JSON.stringify({scope:"local anonymous mock bucket / actual WASI compute only",request_id,attempt,pins:baseline,opts,utc:new Date().toISOString()})+"\n";
fs.writeFileSync(attempt+".started.json",started,{flag:"wx"});
const tasks=[];
const accepted=await call("runner_project_run",{project_id:baseline.project,entry_module:entry,argv:[],request_id,inputs:opts},
 {waitUntil(task){callbacks++;tasks.push(task);}});
assert.equal(accepted.state,"queued");assert.equal(accepted.dispatch,"wait_until");
await Promise.all(tasks);
readonly=true;
const f=await call("runner_result",{job_id:accepted.job_id});
const record={scope:"actual bounded WASI donor, actual v71 project/ledger source in a process with isolated mock R2; directory object staged by hash, no hosted calls",attempt,request_id,
 pins:baseline,start_sha256:sha(started),project_entry:entry,state:f.state,exit_code:f.result?.exit_code??null,job_id:f.job_id,
 attempt_id:f.attempt_id,stop_observed:f.stop_observed===true,execution_manifest:f.execution_manifest,readonly_writes:0,
 real_wasi_guests:real,callbacks,claims,terminals,archives,stdout:f.result?.stdout??"",stderr:f.result?.stderr??"",
 stderr_truncated:f.result?.stderr_truncated,stdout_truncated:f.result?.stdout_truncated,fuel_used:f.result?.fuel_used,
 termination:f.result?.termination??null,error:f.error??null,scope_of_plot_assets:"empty placeholders, not used",guest_wall_ms:Math.round(vmWall*1000)/1000};
record.stdout_sha256=sha(record.stdout);
if(record.state==="succeeded"&&record.exit_code===0&&record.stop_observed&&record.stdout_truncated===false&&record.stderr_truncated===false){
 record.oracle=oracle(record.stdout);
 const saved=Date.now;
 try{
  Date.now=()=>f.finished_at+86400001;
  const original=await call("runner_request_receipt",{request_id,expected_fingerprint:accepted.execution_manifest.request_fingerprint});
  const again=await call("runner_result",{job_id:original.job_id});
  assert.equal(original.stop_observed,true);assert.equal(original.attempt_id,f.attempt_id);
  assert.equal(original.dispatch,"not_requested");assert.deepEqual(f,again);
  record.receipt=original;record.same_after_simulated_expiry=true;
 }finally{Date.now=saved;}
}
record.readonly_writes=readonlyWrites;
assert.deepEqual([real,callbacks,claims,terminals,archives,readonlyWrites],[1,1,1,1,1,0]);
fs.writeFileSync(attempt+".terminal.json",JSON.stringify(record,null,2)+"\n",{flag:"wx"});
console.log(JSON.stringify({attempt,scope:record.scope,state:record.state,exit:record.exit_code,stop:record.stop_observed,guest_ms:record.guest_wall_ms,
 fuel:record.fuel_used,readback:record.same_after_simulated_expiry,result:record.oracle,stderr:record.stderr.slice(-1950),reason:record.termination||record.error||null,ts:new Date().toISOString()}));
