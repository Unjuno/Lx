// This module has only a read-only transport. An unresolved job is never replayed.
export async function recoverOriginal(read, expected) {
 const bad=(code)=>({ok:false,code,replayed:false});
 if(!/^[a-zA-Z0-9_-]{1,80}$/.test(expected?.request_id??'') ||
    !/^[0-9a-f]{64}$/.test(expected?.expected_fingerprint??'') ||
    !/^[0-9a-f]{64}$/.test(expected?.project_id??'') ||
    typeof expected?.entry_module!=='string'||!Array.isArray(expected?.argv)||
    !expected.argv.every(x=>typeof x==='string')||(expected.dependency_id!==undefined&&!/^[0-9a-f]{64}$/.test(expected.dependency_id)))return bad('invalid_expectation');
 if(typeof expected.runtime_build!=='string'||!expected.runtime_build||!/^([a-f0-9]{64})$/.test(expected.source_sha256??''))return bad('invalid_runtime_expectation');
 let r,j;
 try {
  r=await read('runner_request_receipt',{request_id:expected.request_id,expected_fingerprint:expected.expected_fingerprint});
  if(!r||r.code||r.request_id!==expected.request_id||r.request_fingerprint!==expected.expected_fingerprint||
     !/^[a-f0-9]{32}$/.test(r.job_id??''))return {...bad('receipt_missing_or_mismatched'),phase:'acknowledgment'};
  j=await read('runner_result',{job_id:r.job_id});
 }catch{return bad('receipt_unavailable')}
 if(r.state==='result_not_retained'||j?.state==='result_not_retained')return {...bad('result_not_retained'),phase:'retention'};
 const m=j?.execution_manifest, p=m?.project;
 if(!m||m.runtime!=='site-wasi-python'||m.runtime_build!==expected.runtime_build||
    m.source_sha256!==expected.source_sha256||m.abi!=='wasi_snapshot_preview1'||
    m.limits?.fuel!==650000000||m.limits?.guest_linear_memory_bytes!==100663296)
  return bad('runtime_identity_mismatch');
 if(j?.job_id!==r.job_id||m?.request_fingerprint!==expected.expected_fingerprint||
    p?.project_id!==expected.project_id||p?.entry_module!==expected.entry_module||p?.dependency_id!==expected.dependency_id||
    JSON.stringify(p?.argv)!==JSON.stringify(expected.argv))return bad('result_identity_mismatch');
 if(['running','recovery_required'].includes(r.state)||['running','recovery_required'].includes(j.state)||j.recovery_reason==='stop_not_confirmed')
  return {...bad('stop_unknown'),phase:'execution',hold_slot:true};
 if(r.state==='queued'&&j.state==='queued')
  return {...bad('original_queued'),phase:'acknowledgment',job_id:j.job_id};
 if(r.state!=='succeeded' ||r.stop_observed!==true||r.attempt_id!==j.attempt_id||j.state!=='succeeded'||j.stop_observed!==true||!/^[a-f0-9]{32}$/.test(j.attempt_id??'')||
    !Number.isFinite(j.start_committed_at)||j.result?.exit_code!==0)return bad('result_unresolved');
 return {ok:true,replayed:false,request_id:r.request_id,job_id:j.job_id,
         attempt_id:j.attempt_id,fingerprint:r.request_fingerprint,result:j.result};
}
