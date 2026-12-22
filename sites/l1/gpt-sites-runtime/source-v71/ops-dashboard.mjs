const lxOpsStates=new Set(['queued','running','succeeded','failed','recovery_required','stopped_outcome_unknown']);
const lxOpsLanguages=new Set(['python','site-python','site-wasi-python','site-numpy-profile','numeric']);
const lxOpsHash=v=>typeof v==='string'&&/^[0-9a-f]{64}$/.test(v)?v:null;
const lxOpsNum=v=>Number.isSafeInteger(v)&&v>=0?v:null;
const lxOpsID=v=>typeof v==='string'&&/^[0-9a-f]{32}$/.test(v)?v.slice(0,10):null;
function lxOpsItem(j,now){
 const state=j.state==='running'&&lxOpsNum(j.lease_until)!==null&&j.lease_until<=now?'recovery_required':
   (lxOpsStates.has(j.state)?j.state:'unknown');
 const start=lxOpsNum(j.started_at),finish=lxOpsNum(j.finished_at);
 const has=!!j.result&&typeof j.result==='object';
 const trunc=has&&(j.result.stdout_truncated===true||j.result.stderr_truncated===true)?
   'truncated':has&&j.result.stdout_truncated===false&&j.result.stderr_truncated===false?'complete':'unknown';
 return {id:lxOpsID(j.id),state,language:lxOpsLanguages.has(j.language)?j.language:null,
  build:lxOpsHash(j.execution_manifest?.runtime_build),submitted_ms:lxOpsNum(j.submitted_at),
  started_ms:start,finished_ms:finish,duration_ms:start!==null&&finish!==null&&finish>=start?finish-start:null,
  stop_observed:j.stop_observed===true?true:null,
  exit_code:has?lxOpsNum(j.result.exit_code):null,fuel_used:has?lxOpsNum(j.result.fuel_used):null,
  output_record:has?'retained':'not_in_snapshot',capture:trunc};
}
export function lxOpsSnapshot(s,now,ttl,build){
 if(!s||!Array.isArray(s.past))throw Error('ledger_unavailable');
 const active=s.active&&typeof s.active==='object'?lxOpsItem(s.active,now):null;
 const recent=s.past.filter(j=>j&&lxOpsNum(j.finished_at)!==null&&j.finished_at<=now&&now-j.finished_at<ttl)
   .slice(0,24).map(j=>lxOpsItem(j,now));
 return {schema:'lx.ops.snapshot.v1',captured_ms:now,scope:'L1',build:lxOpsHash(build),retention_ms:ttl,
  slot:active?.state??'idle',active,recent};
}
export function lxOpsExport(s){
 const jobs=[...(s.active?[s.active]:[]),...s.recent].map(({id,...x},i)=>({ref:i+1,...x}));
 return {schema:'lx.ops.export.v1',scope:s.scope,captured_ms:s.captured_ms,build:s.build,retention_ms:s.retention_ms,
   slot:s.slot,jobs};
}
