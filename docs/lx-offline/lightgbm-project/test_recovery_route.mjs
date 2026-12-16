// Actual LX JSON-RPC and ledger with a deliberately synthetic executor.
// No model, WebAssembly instance or external Site call is allowed.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import {createHash} from "node:crypto";
import {pathToFileURL} from "node:url";

const workerPins={
  "worker.mjs": "b7293e9470971170710651394166d3b1ef80f15b",
  "research-runner.mjs": "5a2ca35d190e61d9385049b56418bf37aaa7e796",
  "project-bundle.mjs": "64b2416507a6db201eaa811ab50c342051018964",
  "runner-diagnostics.mjs": "e1d1452d27dd285dbd70e6bb5a35ab91ea500957",
  "multipart-probe.mjs": "a01107eb92424b730104ed2729943304d2936b3c",
  "numeric.mjs": "cda108658289051c0929ebbe7898126f150523fe",
  "l1-script.mjs": "8a0149082a4815a9cb26d43472c881990e36078b",
  "transfer-session.mjs": "5c8689561d7e5fbf693588a05bd2fb1a28fe59ec"
};
const [source,dir]=process.argv.slice(2);
assert.equal(process.argv.length,4);
function json(name){return JSON.parse(fs.readFileSync(path.join(dir,name),"utf8"))}
for (const [n,h] of Object.entries(workerPins)) {
 const b=fs.readFileSync(path.join(source,n));
 assert.equal(createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex"),h);
}
globalThis.fetch=()=>{throw Error("no external requests");};
WebAssembly.Instance=new Proxy(WebAssembly.Instance,{construct(){throw Error("guest forbidden in routing audit");}});
globalThis.l1BuildRuntimeDigest="f0".repeat(32);
const upload=json("dataset-put.args.json"),args=json("project-run.args.json");
const {default:worker}=await import(pathToFileURL(path.join(source,"worker.mjs")).href);
const bodyHash=r=>createHash("sha256").update(JSON.stringify(r)).digest("hex");

async function scenario(loseTerminal) {
 const entries=new Map(),queued=[];
 let etags=0,seq=0,submits=0,callbacks=0,claims=0,terminalWrites=0,droppedWrites=0;
 const store={
  async put(k,v,{onlyIf}={}) {
   const old=entries.get(k);
   if(onlyIf?.has("If-None-Match")&&old || onlyIf?.has("If-Match")&&onlyIf.get("If-Match")!=='"'+old?.tag+'"') return null;
   const isTerminal=k.startsWith("research-runner/v1/terminal/");
   if(isTerminal&&loseTerminal){++droppedWrites;return null;}
   if(isTerminal)++terminalWrites;
   const value=typeof v==="string"?v:new Uint8Array(v);
   if(typeof value==="string"&&value.startsWith("{")&&JSON.parse(value).active?.state==="running")++claims;
   const tag=String(++etags); entries.set(k,{value,tag});return{etag:tag};
  },
  async get(k) {
   const e=entries.get(k);if(!e)return null;
   return typeof e.value==="string"?{etag:e.tag,json:async()=>JSON.parse(e.value)}:
    {size:e.value.length,body:new Response(e.value).body};
  }
 };
 globalThis.l1LoadWasi=async()=>({async runWasi(code,options,bucket){
  assert.equal(bucket,store);assert.equal(++callbacks,1);assert.equal(options.projectFiles[0].name,"project.zip");
  return {language:"site-wasi-python",python_version:"3.15.2",exit_code:0,termination:null,
    stderr:"",stdout:"synthetic terminal; no guest or training",fuel_used:1};
 }});
 async function call(name,arg,ctx){
  if(name==="runner_project_run")++submits;
  const id=++seq,payload={jsonrpc:"2.0",id,method:"tools/call",params:{name,arguments:arg}};
  const r=await worker.fetch(new Request("https://lx.invalid/mcp",{method:"POST",headers:{"content-type":"application/json"},
   body:JSON.stringify(payload)}),{PROBE_LOG:store},ctx);
  const j=await r.json();assert.equal(j.id,id);assert.ok(j.result?.structuredContent,JSON.stringify(j));return j.result.structuredContent;
 }
 const ds=await call("runner_dataset_put",upload);assert.equal(ds.dataset_id,args.project_id);
 const ack=await call("runner_project_run",args,{waitUntil(promise){queued.push(promise);}});
 assert.equal(queued.length,1);assert.equal(ack.state,"queued");await queued[0];
 const get=()=>call("runner_result",{job_id:ack.job_id});
 if(loseTerminal){
  const now=Date.now;
  try{
   Date.now=()=>now()+60000;
   const status=await get();
   assert.equal(status.state,"recovery_required");
   assert.equal(status.stop_observed,undefined);
   assert.equal(status.automatically_replayed,false);
   assert.equal(status.slot_held,true);
   assert.equal(droppedWrites,1);
  }finally{Date.now=now;}
 }else{
  const discarded=bodyHash(await get());const recovered=await get();const second=await get();
  assert.equal(discarded,bodyHash(recovered));assert.deepEqual(recovered,second);
  assert.equal(recovered.job_id,ack.job_id);assert.equal(recovered.stop_observed,true);
  assert.equal(recovered.state,"succeeded");assert.equal(terminalWrites,1);
 }
 assert.deepEqual([submits,callbacks,claims],[1,1,1]);
 return {state:loseTerminal?"recovery_required":"recovered_read_only",submit_calls:submits,synthetic_callbacks:callbacks,
  ledger_claims:claims,terminal_writes:terminalWrites,discarded_terminal_writes:droppedWrites,
  real_guests:0,training_runs:0};
}

console.log(JSON.stringify({scope:"pinned in-process LX worker with synthetic output; no WASI or model",scenarios:[
 await scenario(false),await scenario(true)]},null,2));
