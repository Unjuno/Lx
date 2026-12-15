// Offline packaged L1 Worker regression. All records are fabricated.
// The caller must verify the package hash and block external fetch/guests.
// This tests responses after the Sites gateway; it cannot test Site audience.
const day = 86_400_000;
const prefix = "research-runner/v1/";
const stateKey = prefix+"state.json";
const origin = "https://fixture.invalid";
const enc = new TextEncoder();
const fmt = i => i.toString(16).padStart(2,"0").repeat(16);
const h = i => i.toString(16).padStart(2,"0").repeat(32);
const sha = async b => Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",b)),
  x=>x.toString(16).padStart(2,"0")).join("");
const marks = ["synthetic-body-marker","synthetic-stdout-marker","synthetic-stderr-marker",
  "synthetic-request-marker","synthetic-owner-marker","synthetic-workspace-marker"];

function expect(ok,reason) {
  if (!ok) throw Error("recovery boundary: "+reason);
}

const job = (i,now,delta=0) => ({id:fmt(i),request_id:marks[3]+i,fingerprint:h(i),
  submitted_at:now-day-100000,attempt_id:fmt(i+32),finished_at:now-day+delta,
  language:"site-wasi-python",state:"succeeded",stop_observed:true,
  result:{exit_code:0,stdout:marks[1],stderr:marks[2],stdout_truncated:false,stderr_truncated:false},
  execution_manifest:{runtime_build:h(15),request_fingerprint:h(i),owner:marks[4]}});
const request = ({id,request_id,fingerprint,submitted_at})=>({id,request_id,fingerprint,submitted_at});
const terminalKey = ({id,attempt_id})=>prefix+`terminal/${id}/${attempt_id}.json`;
const archiveKey = ({id})=>prefix+`archived-result/${id}.json`;
const terminal = j=>({job_id:j.id,attempt_id:j.attempt_id,stop_observed:true,finished_at:j.finished_at,
  outcome:{state:j.state,error:j.error,result:j.result}});

export async function checkRecoveryBoundaries(fetchWorker, named) {
  expect(typeof fetchWorker==="function" && typeof named==="boolean","arguments");
  const now=Date.now(), active=job(1,now);
  delete active.finished_at;delete active.result;delete active.stop_observed;
  Object.assign(active,{state:"running",lease:fmt(10),lease_until:now-10_000,
    started_at:now-40_000,payload:marks[0],workspaceFiles:[marks[5]]});
  const recent=job(2,now,60000), old=job(3,now), older=job(4,now,-60000), saved=job(5,now,-60000),
    broken=job(6,now,-60000), failed=job(7,now,-60000);
  const answer=enc.encode("42"), digest=await sha(answer);
  Object.assign(saved.execution_manifest,{result_retention:"archived",
    outputs:[{name:"answer",max_bytes:32,mime_type:"application/octet-stream"}]});
  saved.result.binary_outputs=[{name:"answer",dataset_id:digest,sha256:digest,bytes:answer.length,
    mime_type:"application/octet-stream"}];
  broken.execution_manifest.result_retention="archived";  // no intact terminal for this receipt
  Object.assign(failed,{state:"failed",error:"site_runtime_error",result:{exit_code:1}});
  failed.execution_manifest.result_retention="archived";
  const ledger={active,past:[recent,old,older],requests:[active,recent,old,older,saved,broken,failed].map(request)};
  const data=new Map(Object.entries({
    [stateKey]:JSON.stringify(ledger), [archiveKey(saved)]:JSON.stringify(saved),
    [archiveKey(broken)]:JSON.stringify(broken), [archiveKey(failed)]:JSON.stringify(failed),
    [terminalKey(saved)]:JSON.stringify(terminal(saved)), [terminalKey(failed)]:JSON.stringify(terminal(failed)),
    [terminalKey(recent)]:JSON.stringify(terminal(recent)), [terminalKey(old)]:JSON.stringify(terminal(old)),
    [terminalKey(older)]:JSON.stringify(terminal(older)),[prefix+"datasets/"+digest]:answer
  }));
  const original=Array.from(data);
  let checks=0, reads=0, writes=0, starts=0, ordinal=0;
  const pass=(ok,label)=>{expect(ok,label);checks++;};
  const read=(k)=>{
    reads++;
    const value=data.get(k);
    if (value===undefined)return null;
    const b=typeof value==="string"?enc.encode(value):value.slice();
    return {etag:"test-version",size:b.length,json:async()=>JSON.parse(value),
      arrayBuffer:async()=>b.slice().buffer,
      body:new ReadableStream({start(c){c.enqueue(b);c.close();}})};
  };
  const refuse=()=>{writes++;throw Error("storage write in read-only fixture");};
  const bucket=Object.freeze({get:async k=>read(k),head:async k=>read(k),
    put:refuse,delete:refuse,createMultipartUpload:refuse,resumeMultipartUpload:refuse});
  const env=Object.freeze({PROBE_LOG:bucket});
  const ctx={waitUntil(){starts++;throw Error("guest scheduling in read-only fixture");}};
  const call=(path,options={},b=env)=>fetchWorker(new Request(origin+path,options),b,ctx);
  const rpc=async(name,args,b=env)=>{
    const id=++ordinal;
    const r=await call("/mcp",{method:"POST",headers:{"content-type":"application/json"},
      body:JSON.stringify({jsonrpc:"2.0",id,method:"tools/call",params:{name,arguments:args}})},b);
    const dto=await r.json();
    expect(r.status===200 && dto.id===id && /\bno-store\b/.test(r.headers.get("Cache-Control")||""),
      "mcp-envelope");
    return dto.error ? {rpc_code:dto.error.code} : dto.result.structuredContent;
  };
  const receipt=(j,fn=j.fingerprint)=>rpc("runner_request_receipt",
    {request_id:j.request_id,expected_fingerprint:fn});
  const stopped=await rpc("runner_result",{job_id:active.id});
  pass(stopped.state==="recovery_required" && stopped.recovery_reason==="stop_not_confirmed"
    && stopped.slot_held===true && stopped.automatically_replayed===false
    && stopped.stop_observed!==true && stopped.result===undefined,"unknown-stop");
  const live=await receipt(active);
  pass(live.state==="recovery_required" && live.dispatch==="not_requested" && live.attempt_id===active.attempt_id
    && live.stop_observed!==true,"unknown-stop-receipt");
  const noFingerprint=await receipt(active,h(14));
  pass(noFingerprint.code==="receipt_fingerprint_mismatch" && noFingerprint.safe_to_retry===false,
    "fingerprint-mismatch-not-retryable");
  const noReceipt=await receipt(job(8,now));
  pass(noReceipt.code==="receipt_not_found" && noReceipt.safe_to_retry===false,"unknown-request-not-retryable");
  pass((await rpc("runner_result",{job_id:fmt(8)})).code==="unknown_job","unknown-job-not-cold");
  pass((await receipt(recent)).state==="succeeded"
    && (await rpc("runner_result",{job_id:recent.id})).result?.stdout===marks[1],"inside-retention");
  for (const j of [old,older]) {
    const r=await rpc("runner_result",{job_id:j.id}), a=await receipt(j);
    pass(r.state==="result_not_retained" && r.automatically_replayed===false
      && a.state==="result_not_retained" && a.dispatch==="not_requested"
      && a.job_id===j.id && !("result" in r),"outside-retention-known");
  }
  const s=await receipt(saved), failedResult=await rpc("runner_result",{job_id:failed.id});
  if (named) {
    const result=await rpc("runner_output_read",{job_id:saved.id,name:"answer",offset:0,length:2});
    pass(s.state==="succeeded" && s.stop_observed===true && s.attempt_id===saved.attempt_id
      && result.name==="answer" && result.chunk_sha256===digest && atob(result.base64)==="42","archive-binary");
    pass(failedResult.state==="failed" && failedResult.stop_observed===true
      && failedResult.result?.exit_code===1,"archive-failure");
    pass((await receipt(broken)).code==="storage_or_runtime_error","missing-terminal-not-cold");
  } else {
    pass(s.state==="result_not_retained" && s.dispatch==="not_requested"
      && failedResult.state==="result_not_retained","legacy-reader-is-not-compatible");
  }
  // The restricted web dashboard is a summary, not an authorization gate or backup.
  for (const part of ["status","export"]) {
    const url="/api/lx/ops/v1/"+part, r=await call(url), text=await r.text(), dto=JSON.parse(text);
    const common=r.status===200 && /\bprivate\b/.test(r.headers.get("Cache-Control")||"")
      && /\bno-store\b/.test(r.headers.get("Cache-Control")||"") && dto.scope==="L1"
      && dto.slot==="recovery_required";
    pass(common && marks.every(m=>!text.includes(m))
      && [active.id,active.attempt_id,active.lease,recent.id,recent.attempt_id,recent.fingerprint].every(z=>!text.includes(z)),
      "dashboard-redaction-"+part);
    if (part==="status")pass(dto.active?.id===active.id.slice(0,10) && dto.recent?.length===1,
      "dashboard-current-vs-expired");
    else pass(dto.jobs?.length===2 && dto.jobs.every((a,i)=>a.ref===i+1 && !("id" in a))
      && /^attachment;/.test(r.headers.get("Content-Disposition")||""),"export-redaction-and-shape");
    const prev=reads;
    pass((await call(url,{method:"POST"})).status===405 && reads===prev,"dashboard-method-"+part);
    pass((await call(url,{},{})).status===503,"dashboard-missing-binding-"+part);
  }
  const prev=reads;
  pass((await call("/api/lx/not-a-route")).status===404 && reads===prev,"unrelated-http-route");
  // Missing state is NOT proven idle. These versions synthesize empty
  // state on null reads. A verified restore must refuse before routing.
  const empty={PROBE_LOG:{...bucket,get:async k=>k===stateKey?null:read(k)}};
  const missing=await call("/api/lx/ops/v1/status",{},empty);
  const looksIdle=missing.status===200 && (await missing.json()).slot==="idle";
  const corrupt={PROBE_LOG:{...bucket,get:async k=>k===stateKey?
    {json:async()=>{throw Error("synthetic corrupt ledger");}}:read(k)}};
  pass((await call("/api/lx/ops/v1/status",{},corrupt)).status===503,"corrupt-ledger-is-not-idle");
  pass((await receipt(active,h(1))).attempt_id===active.attempt_id,"attempt-stable");
  pass(writes===0 && starts===0 && original.length===data.size
    && original.every(([k,v])=>data.get(k)===v),"ledger-and-guests-untouched");
  return {checks,writes,starts,missing_ledger_idle_hazard:looksIdle,
    can_read_named_archive:named,gateway_not_exercised:true};
}
