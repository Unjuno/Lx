// This module has only a read-only transport. An unresolved job is never replayed.
export async function recoverOriginal(read, expected) {
 const bad=(code)=>({ok:false,code,replayed:false});
 if(!/^[a-zA-Z0-9_-]{1,80}$/.test(expected?.request_id??'') ||
    !/^[0-9a-f]{64}$/.test(expected?.expected_fingerprint??'') ||
    !/^[0-9a-f]{64}$/.test(expected?.project_id??'') ||
    !/^[0-9a-f]{64}$/.test(expected?.model_sha256??''))return bad('invalid_expectation');
 let r,j;
 try {
  r=await read('runner_request_receipt',{request_id:expected.request_id,expected_fingerprint:expected.expected_fingerprint});
  if(!r||r.code||r.request_id!==expected.request_id||r.request_fingerprint!==expected.expected_fingerprint||
     !/^[a-f0-9]{32}$/.test(r.job_id??''))return bad('receipt_missing_or_mismatched');
  j=await read('runner_result',{job_id:r.job_id});
 }catch{return bad('receipt_unavailable')}
 const m=j?.execution_manifest, p=m?.project;
 if(j?.job_id!==r.job_id||m?.request_fingerprint!==expected.expected_fingerprint||
    p?.project_id!==expected.project_id||p?.entry_module!=='main'||p?.argv?.length!==1||
    p.argv[0]!==expected.model_sha256)return bad('result_identity_mismatch');
 if(r.state!=='succeeded'||r.stop_observed!==true||r.attempt_id!==j.attempt_id||j.state!=='succeeded'||j.stop_observed!==true||!/^[a-f0-9]{32}$/.test(j.attempt_id??'')||
    !Number.isFinite(j.start_committed_at)||j.result?.exit_code!==0)return bad('result_unresolved');
 return {ok:true,replayed:false,request_id:r.request_id,job_id:j.job_id,
         attempt_id:j.attempt_id,fingerprint:r.request_fingerprint,result:j.result};
}
