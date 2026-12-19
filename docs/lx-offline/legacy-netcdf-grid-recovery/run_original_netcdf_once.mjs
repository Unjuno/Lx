import assert from "node:assert/strict";
import fs from "node:fs";
import {createHash} from "node:crypto";
import {gunzipSync} from "node:zlib";
import {spawnSync} from "node:child_process";
import {performance} from "node:perf_hooks";
import path from "node:path";
import {pathToFileURL} from "node:url";
const sha=b=>createHash("sha256").update(b).digest("hex");
const canonical="f6868cfa8a9a95e0298ea143d79cae4ca510143269597b48759291e1c54cd5e2";
const verify=b=>{
 assert.equal(b.byteLength,8783);assert.equal(sha(b),canonical);
 const p=spawnSync("python3",["-IB","verify_native_netcdf.py"],{input:b,encoding:"utf8",maxBuffer:16384});
 if(p.status!==0)throw Error(p.stderr);
 return JSON.parse(p.stdout);
};
const [mode,source,dist,projectPin,attempt]=process.argv.slice(2);
assert(/^[a-z0-9-]{1,54}$/.test(attempt));
if(mode==="--verify-saved"){
 const r=JSON.parse(fs.readFileSync(attempt+".terminal.json"));
 assert.equal(sha(fs.readFileSync(attempt+".started.json")),r.start_sha256);
 assert.equal(r.stop_observed,true);assert.equal(r.state,"succeeded");assert.equal(r.exit_code,0);
 assert.equal(r.same_archived_result_after_24h,true);assert.equal(r.mock_readback_writes,0);
 const b=Buffer.from(r.saved_fixture_base64,"base64");
 assert.deepEqual(verify(b),r.native_independent);
 console.log(JSON.stringify({native:r.native_independent,guests_started:0,saved_only:true}));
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
const project=fs.readFileSync("project-r2.zip");assert.equal(sha(project),pins.project);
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
const request_id="offline-fixed-netcdf-"+attempt;
const opts={fuel:160000000,retain_result:true,outputs:[{name:"netcdf_grid",max_bytes:8783}]};
const start=JSON.stringify({scope:"standalone local; no hosted state", request_id,pins,opts,utc:new Date().toISOString()})+"\n";
fs.writeFileSync(attempt+".started.json",start,{flag:"wx"});
const tasks=[];
const a=await tools("runner_project_run",{project_id:projectPin,entry_module:"lx_original_netcdf_grid",argv:[],request_id,inputs:opts},
 {waitUntil(p){callbacks++;tasks.push(p);}});
assert.equal(a.state,"queued");
await Promise.all(tasks);
readOnly=true;
const f=await tools("runner_result",{job_id:a.job_id});
const result={scope:"fixed-schema NetCDF4 writer and actual WASI, standard v71 source project and named outputs; mock R2; not netCDF4-python or hosting",
 start_sha256:sha(start),pins,request_id,state:f.state,exit_code:f.result?.exit_code??null,stop_observed:f.stop_observed===true,
 attempt_id:f.attempt_id,job_id:f.job_id,execution_manifest:f.execution_manifest,stdout:f.result?.stdout,stderr:f.result?.stderr,
 fuel:f.result?.fuel_used,guest_ms:Math.round(1000*runMs)/1000,callbacks,guests,claims,terminals,archives};
const chunks=async()=>{
 const buffers=[];
 for(const [offset,length] of [[0,8192],[8192,591]]){
  const q=await tools("runner_output_read",{job_id:a.job_id,name:"netcdf_grid",offset,length});
  assert.equal(q.attempt_id,f.attempt_id);assert.equal(q.job_id,a.job_id);assert.equal(q.sha256,canonical);
  assert.equal(q.offset,offset);assert.equal(q.length,length);
  const b=Buffer.from(q.base64,"base64");assert.equal(b.length,length);assert.equal(sha(b),q.chunk_sha256);
  buffers.push(b);
 }
 return Buffer.concat(buffers);
};
if(f.state==="succeeded"&&f.stop_observed===true&&f.result.exit_code===0){
 assert.equal(f.result.stdout_truncated,false);assert.equal(f.result.stderr_truncated,false);
 const {binary_outputs:o}=f.result;
 assert.equal(o.length,1);assert.equal(o[0].name,"netcdf_grid");assert.equal(o[0].bytes,8783);assert.equal(o[0].sha256,canonical);
 const before=await chunks();
 const save=Date.now;
 try{
  Date.now=()=>f.finished_at+86400001;
  const rec=await tools("runner_request_receipt",{request_id,expected_fingerprint:a.execution_manifest.request_fingerprint});
  assert.equal(rec.job_id,a.job_id);assert.equal(rec.attempt_id,f.attempt_id);assert.equal(rec.stop_observed,true);assert.equal(rec.dispatch,"not_requested");
  const after=await tools("runner_result",{job_id:rec.job_id});
  assert.deepEqual(f,after);const reread=await chunks();assert.deepEqual(before,reread);
  result.receipt=rec;result.named_output=o[0];result.same_archived_result_after_24h=true;result.saved_fixture_base64=before.toString("base64");
  result.native_independent=verify(before);result.ranges=[8192,591];result.actual_binary_reads=4;
 }finally{Date.now=save;}
}
result.mock_readback_writes=rrWrites;result.external_calls=external;
assert.deepEqual([guests,callbacks,claims,terminals,archives,rrWrites,external],[1,1,1,1,1,0,0]);
fs.writeFileSync(attempt+".terminal.json",JSON.stringify(result,null,2)+"\n",{flag:"wx"});
console.log(JSON.stringify({scope:result.scope,state:result.state,stop:result.stop_observed,exit:result.exit_code,
  fuel:result.fuel,guest_ms:result.guest_ms,native:result.native_independent,archive_reread:result.same_archived_result_after_24h,
  tty:!result.native_independent?result.stderr?.slice(-1400):undefined,utc:new Date().toISOString()}));
