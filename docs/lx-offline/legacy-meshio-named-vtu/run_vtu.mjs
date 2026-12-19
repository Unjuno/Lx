import assert from "node:assert/strict";
import fs from "node:fs";
import {createHash} from "node:crypto";
import {gunzipSync} from "node:zlib";
import {spawnSync} from "node:child_process";
import {performance} from "node:perf_hooks";
import path from "node:path";
import {pathToFileURL} from "node:url";
const sha=b=>createHash("sha256").update(b).digest("hex");
const verify=b=>{
 assert(b.byteLength>0&&b.byteLength<4096);
 const p=spawnSync("python3",["-IB","verify_vtu.py"],{input:b,encoding:"utf8",maxBuffer:16384});
 if(p.status!==0)throw Error(p.stderr);
 return JSON.parse(p.stdout);
};
const [mode,source,dist,projectPin,attempt]=process.argv.slice(2);
assert(/^[a-z0-9-]{1,54}$/.test(attempt));
if(mode==="--verify-saved"){
 const begin=fs.readFileSync(attempt+".started.json");
 const a=JSON.parse(begin), r=JSON.parse(fs.readFileSync(attempt+".terminal.json")), t=r.receipt, e=r.execution_manifest;
 assert.equal(sha(begin),r.start_sha256);assert.deepEqual(a.pins,r.pins);
 assert.equal(a.request_id,r.request_id);assert.equal(t.request_id,r.request_id);
 assert.equal(t.job_id,r.job_id);assert.equal(t.attempt_id,r.attempt_id);
 assert.equal(t.request_fingerprint,e.request_fingerprint);
 assert.equal(t.dispatch,"not_requested");assert.equal(t.stop_observed,true);
 assert.equal(a.opts.retain_result,true);assert.equal(e.result_retention,"archived");
 assert.equal(a.pins.project,e.project.project_id);
 assert.equal(e.project.entry_module,"lx_fixed_triangle");
 assert.equal(r.stop_observed,true);assert.equal(r.state,"succeeded");assert.equal(r.exit_code,0);
 assert.equal(r.stderr,"");assert.equal(r.same_archived_result_after_24h,true);
 assert.deepEqual([r.guests,r.callbacks,r.claims,r.terminals,r.archives,r.actual_binary_reads,
                   r.mock_readback_writes,r.external_calls],[1,1,1,1,1,2,0,0]);
 const b=Buffer.from(r.saved_fixture_base64,"base64");
 assert.equal(b.toString("base64"),r.saved_fixture_base64);
 assert.equal(r.named_output.name,"legacy_triangle_vtu");assert.equal(r.named_output.bytes,b.length);
 assert.deepEqual(r.ranges,[b.length]);assert.equal(sha(b),r.named_output.sha256);
 assert.deepEqual(verify(b),r.binary_independent);
 console.log(JSON.stringify({binary_oracle:r.binary_independent,guests_started:0,saved_only:true}));
 process.exit(0);
}
assert.equal(mode,"--run");assert(/^[a-f0-9]{64}$/.test(projectPin));
for(const f of [attempt+".started.json",attempt+".terminal.json"])assert(!fs.existsSync(f),"never replay a started attempt");
const rd=(d,f)=>fs.readFileSync(path.resolve(d,f));
const link=(d,f)=>pathToFileURL(path.resolve(d,f)).href;
const py=rd(dist,"python315-metered.wasm"), gzip=gunzipSync(rd(source,"fixtures/site-wasi/research-integrated.zip.gz"));
const pins={project:projectPin, metered:"03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652",
 stdlib:"b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1",
 loader:"2bf406022e920be4e1ff72c6e8ae0edfd14808e1cba5fd07499b344ff575c880",
 worker:"570943835c17cf577b6be6a818dca82b9f8255cdc027fec1128763004d96d66c"};
assert.equal(sha(py),pins.metered);assert.equal(sha(gzip),pins.stdlib);
assert.equal(sha(rd(dist,"site-wasi-runtime.mjs")),pins.loader);assert.equal(sha(rd(source,"research-runner.mjs")),pins.worker);
const shim=["debug.js","fd.js","fs_mem.js","fs_opfs.js","index.js","strace.js","tsconfig.tsbuildinfo","wasi.js","wasi_defs.js"];
assert.equal(sha(JSON.stringify(shim.map(f=>[f,sha(rd(dist,"shim/dist/"+f))]))),"699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9");
const {archiveSpec}=await import(link(dist,"archive-spec.mjs"));
const placeholders=Object.fromEntries(Object.keys(archiveSpec.paths).map(p=>[p,[0,0]]));
assert.equal(Object.keys(placeholders).length,204);
const {createWasiRunner}=await import(link(dist,"site-wasi-runtime.mjs"));
const {researchCall}=await import(link(source,"research-runner.mjs"));
const project=fs.readFileSync("project.zip");assert.equal(sha(project),pins.project);
let external=0;globalThis.fetch=()=>{external++;throw Error("network forbidden");};
const guest=createWasiRunner(new WebAssembly.Module(py),gzip,new Uint8Array(),placeholders);
const m=new Map();
let seq=0,callbacks=0,guests=0,claims=0,terminals=0,archives=0,runMs=0,readOnly=false,rrWrites=0;
const conn=()=>({
 get:async(k)=>{const o=m.get(k);if(!o)return null;return {size:o.b.length,etag:o.etag,body:new Response(o.b).body,
  json:async()=>JSON.parse(o.b.toString()),arrayBuffer:async()=>Uint8Array.from(o.b).buffer};},
 put:async(k,b,{onlyIf}={})=>{
  if(readOnly){rrWrites++;throw Error("readback writes forbidden");}
  const old=m.get(k),match=onlyIf?.get("If-Match"),create=onlyIf?.get("If-None-Match");if(match&&match!=='"'+old?.etag+'"'||create==="*"&&old)return null;
  const body=Buffer.from(b);
  if(k.endsWith("/state.json")&&JSON.parse(body)?.active?.state==="running"&&old&&JSON.parse(old.b)?.active?.state==="queued")claims++;
  if(k.includes("/terminal/"))terminals++;
  if(k.includes("/archived-result/"))archives++;
  const r={b:body,etag:String(++seq)};m.set(k,r);return {...r,size:body.length};
 }
});
const tools=(name,args,ctx=null)=>researchCall(conn(),name,args,ctx,p=>{
 guests++;
 const first=performance.now();
 const r=guest(p.code,{...p.inputs,projectFiles:p.projectFiles});
 runMs=performance.now()-first;
 return r;
});
const up=await tools("runner_dataset_put",{base64:project.toString("base64"),expected_sha256:projectPin});
assert.equal(up.dataset_id,projectPin);
const request_id="offline-fixed-vtu-"+attempt;
const opts={fuel:650000000,retain_result:true,outputs:[{name:"legacy_triangle_vtu",max_bytes:4096}]};
const start=JSON.stringify({scope:"standalone local; no hosted state", request_id,pins,opts,utc:new Date().toISOString()})+"\n";
fs.writeFileSync(attempt+".started.json",start,{flag:"wx"});
const tasks=[];
const a=await tools("runner_project_run",{project_id:projectPin,entry_module:"lx_fixed_triangle",argv:[],request_id,inputs:opts},
 {waitUntil(p){callbacks++;tasks.push(p);}});
assert.equal(a.state,"queued");
await Promise.all(tasks);
readOnly=true;
const f=await tools("runner_result",{job_id:a.job_id});
const result={scope:"meshio 5.3.5 VTU-only profile, old fixed triangle once on local WASI; standard v71 source and mixed public ZIP; mock R2, not hosting/L1 runtime identity",
 start_sha256:sha(start),pins,request_id,state:f.state,exit_code:f.result?.exit_code??null,stop_observed:f.stop_observed===true,
 attempt_id:f.attempt_id,job_id:f.job_id,execution_manifest:f.execution_manifest,stdout:f.result?.stdout,stderr:f.result?.stderr,
 fuel:f.result?.fuel_used,guest_ms:Math.round(1000*runMs)/1000,callbacks,guests,claims,terminals,archives};
const decl=f.result?.binary_outputs?.[0];
const chunks=async()=>{
 const buffers=[];
 for(const [offset,length] of [[0,decl.bytes]]){
  const q=await tools("runner_output_read",{job_id:a.job_id,name:"legacy_triangle_vtu",offset,length});
  assert.equal(q.attempt_id,f.attempt_id);assert.equal(q.job_id,a.job_id);assert.equal(q.sha256,decl.sha256);
  assert.equal(q.offset,offset);assert.equal(q.length,length);
  const b=Buffer.from(q.base64,"base64");assert.equal(b.length,length);assert.equal(sha(b),q.chunk_sha256);
  buffers.push(b);
 }
 return Buffer.concat(buffers);
};
if(f.state==="succeeded"&&f.stop_observed===true&&f.result.exit_code===0){
 assert.equal(f.result.stdout_truncated,false);assert.equal(f.result.stderr_truncated,false);
 const {binary_outputs:o}=f.result;
 assert.equal(o.length,1);assert.equal(o[0].name,"legacy_triangle_vtu");assert(o[0].bytes>0&&o[0].bytes<4096);assert.match(o[0].sha256,/^[0-9a-f]{64}$/);
 const before=await chunks();
 const save=Date.now;
 try{
  Date.now=()=>f.finished_at+86400001;
  const rec=await tools("runner_request_receipt",{request_id,expected_fingerprint:a.execution_manifest.request_fingerprint});
  assert.equal(rec.job_id,a.job_id);assert.equal(rec.attempt_id,f.attempt_id);assert.equal(rec.stop_observed,true);assert.equal(rec.dispatch,"not_requested");
  const after=await tools("runner_result",{job_id:rec.job_id});
  assert.deepEqual(f,after);const reread=await chunks();assert.deepEqual(before,reread);
  result.receipt=rec;result.named_output=o[0];result.same_archived_result_after_24h=true;result.saved_fixture_base64=before.toString("base64");
  assert.equal(sha(before),decl.sha256);
  result.binary_independent=verify(before);result.ranges=[decl.bytes];result.actual_binary_reads=2;
  const guestSummary=JSON.parse(f.result.stdout);
  for(const k of ["points","triangles","field_sum","sha256"])assert.equal(guestSummary[k],result.binary_independent[k]);
 }finally{Date.now=save;}
}
result.mock_readback_writes=rrWrites;result.external_calls=external;
assert.deepEqual([guests,callbacks,claims,terminals,archives,rrWrites,external],[1,1,1,1,1,0,0]);
fs.writeFileSync(attempt+".terminal.json",JSON.stringify(result,null,2)+"\n",{flag:"wx"});
console.log(JSON.stringify({scope:result.scope,state:result.state,stop:result.stop_observed,exit:result.exit_code,
  fuel:result.fuel,guest_ms:result.guest_ms,binary_oracle:result.binary_independent,archive_reread:result.same_archived_result_after_24h,
  tty:!result.binary_independent?result.stderr?.slice(-1400):undefined,utc:new Date().toISOString()}));

