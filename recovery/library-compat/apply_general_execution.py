"""Apply bounded general-purpose execution features to a local library candidate.

No live Site access. Exact source guards; canonical v68 and all old keys remain.
"""
import argparse
from pathlib import Path


ARCHIVE = """const rrArchiveKey=id=>'research-runner/v1/archived-result/'+id+'.json';
async function rrReadArchived(b,known){
 if(!known)return null;
 const obj=await b.get(rrArchiveKey(known.id));if(!obj)return null;
 const j=await obj.json();
 if(j.id!==known.id||j.request_id!==known.request_id||j.fingerprint!==known.fingerprint||
    j.execution_manifest?.request_fingerprint!==known.fingerprint||
    j.execution_manifest?.result_retention!=='archived'||!rrid.test(j.attempt_id??'')||
    j.stop_observed!==true||!['succeeded','failed'].includes(j.state))throw Error('archive_integrity');
 const o=await b.get(rrTerminalKey(j.id,j.attempt_id));if(!o)throw Error('archive_integrity');
 const r=await o.json();
 if(r.job_id!==j.id||r.attempt_id!==j.attempt_id||r.stop_observed!==true||
    r.finished_at!==j.finished_at||r.outcome?.state!==j.state||
    r.outcome?.error!==j.error||JSON.stringify(r.outcome?.result)!==JSON.stringify(j.result))throw Error('archive_integrity');
 return j;
}
async function rrArchiveTerminal(b,done){
 const key=rrArchiveKey(done.id),raw=JSON.stringify(done);
 if(await b.put(key,raw,{onlyIf:new Headers({'If-None-Match':'*'})}))return;
 const old=await b.get(key);
 if(!old||JSON.stringify(await old.json())!==raw)throw Error('archive_integrity');
}
"""
BINARY = """async function rrStoreBinary(b,data){
 if(!(data instanceof Uint8Array)||!data.length||data.length>rrArtifactMax)return {error:'binary_artifact_size'};
 const sha256=await rrDatasetHash(data),key=rrDatasetKey(sha256);
 try{
  const stored=await b.put(key,data,{onlyIf:new Headers({'If-None-Match':'*'}),sha256,httpMetadata:{contentType:'application/octet-stream'}});
  if(stored?.size!==undefined&&stored.size!==data.length)return {error:'artifact_storage_failed'};
  // Also verify an already-existing content-addressed object before referencing it.
  const saved=await l1LoadBundle(b,sha256);
  if(saved.byteLength!==data.byteLength)return {error:'artifact_storage_failed'};
 }catch{return {error:'artifact_storage_failed'};}
 return {binary_artifact:{dataset_id:sha256,sha256,bytes:data.length,mime_type:'application/octet-stream'}};
}
async function rrReadBinary(b,j,offset,length){
 if(!j)return {code:'unknown_job'};
 const m=j.result?.binary_artifact;
 if(j.state!=='succeeded'||j.stop_observed!==true||!m||!rrid.test(j.attempt_id??'')||
    !rrFileHash.test(m.sha256??'')||m.dataset_id!==m.sha256||m.mime_type!=='application/octet-stream'||
    !Number.isSafeInteger(m.bytes)||m.bytes<1||m.bytes>rrArtifactMax)return {code:'artifact_unavailable'};
 if(offset>m.bytes-length)return {code:'invalid_artifact_range'};
 const o=await b.get(rrTerminalKey(j.id,j.attempt_id));if(!o)return {code:'artifact_unavailable'};
 const r=await o.json();
 if(r.job_id!==j.id||r.attempt_id!==j.attempt_id||r.stop_observed!==true||r.finished_at!==j.finished_at||
    r.outcome?.state!=='succeeded'||JSON.stringify(r.outcome?.result?.binary_artifact)!==JSON.stringify(m))
  return {code:'artifact_unavailable'};
 let data;try{data=await l1LoadBundle(b,m.sha256)}catch{return {code:'artifact_integrity_mismatch'}}
 if(data.length!==m.bytes)return {code:'artifact_integrity_mismatch'};
 const part=data.subarray(offset,offset+length);
 return {...m,job_id:j.id,attempt_id:j.attempt_id,offset,length,chunk_sha256:await rrDatasetHash(part),
  base64:btoa(String.fromCharCode(...part))};
}
"""
PROJECT_DATASET = """   const opts=a.inputs===undefined?{}:a.inputs;
   const invalid=rrWasiOptionsError(opts);if(invalid)return {code:invalid};
   if(a.dependency_id&&opts.dependency_ids?.length)return {code:'invalid_dependency_ids'};
   if(a.dataset!==undefined){
    const d=a.dataset;
    if(!d||typeof d!=='object'||Array.isArray(d)||Object.keys(d).some(k=>!['dataset_id','offset','length'].includes(k))||
       typeof d.dataset_id!=='string'||!rrFileHash.test(d.dataset_id)||
       !Number.isSafeInteger(d.offset)||d.offset<0||!Number.isSafeInteger(d.length)||d.length<1||d.length>rrDatasetRangeMax)
     return {code:'invalid_dataset_range'};
    const size=await l1DatasetSize(b,d.dataset_id);
    if(size===null)return {code:'dataset_not_found'};
    if(d.offset>size-d.length)return {code:'invalid_dataset_range'};
    dataset={id:d.dataset_id,offset:d.offset,length:d.length};
   }
"""
PATCHES = {
 "research-runner.mjs": [
  ("Set inputs.artifact to png to opt in to one PNG up to 64 KiB;", "Set inputs.artifact to png or binary for one bounded 64 KiB output; inputs.retain_result=true opts into archived result recovery;"),
  ("fuel and PNG artifact options match inline WASI.", "fuel, PNG/binary artifact and result retention options match inline WASI."),
  ("optionally with a separately uploaded pure-Python dependency ZIP. Each ZIP at most 256 KiB.", "with a legacy dependency ZIP or inputs.dependency_ids, plus an optional read-only dataset range. Each ZIP at most 256 KiB."),
  ("argv:{type:'array',maxItems:12,items:{type:'string',maxLength:256}}},['request_id','project_id','entry_module']", "argv:{type:'array',maxItems:12,items:{type:'string',maxLength:256}},inputs:rrinputs,dataset:rrSchema({dataset_id:rrHashField,offset:{type:'integer',minimum:0},length:{type:'integer',minimum:1,maximum:rrDatasetRangeMax}},['dataset_id','offset','length'])},['request_id','project_id','entry_module']"),
  (" rrTool('runner_continue',", " rrTool('runner_binary_read','Read up to 8192 bytes of a completed binary artifact by job ID; verify the returned hashes. No job starts.',rrSchema({job_id:rrJobId,offset:{type:'integer',minimum:0},length:{type:'integer',minimum:1,maximum:8192}},['job_id','offset','length']),true),\n rrTool('runner_continue',"),
  ("  ...(project?{project}:{}),", "  ...(wasi&&a.inputs?.artifact==='binary'?{artifact:{mime_type:'application/octet-stream',max_bytes:65536}}:{}),\n  ...(wasi&&a.inputs?.retain_result===true?{result_retention:'archived'}:{}),\n  ...(project?{project}:{}),"),
  ("async function rrPublishTerminal(b,id,attempt){", ARCHIVE+BINARY+"async function rrPublishTerminal(b,id,attempt){"),
  ("  const done={...kept,...r.outcome,finished_at:r.finished_at,stop_observed:true};\n  const past=", "  const done={...kept,...r.outcome,finished_at:r.finished_at,stop_observed:true};\n  if(done.execution_manifest?.result_retention==='archived')await rrArchiveTerminal(b,done);\n  const past="),
  ("const opted=program.language==='site-wasi-python'&&program.inputs?.artifact==='png';", "const opted=program.language==='site-wasi-python'&&['png','binary'].includes(program.inputs?.artifact);"),
  ("const output=await rrStoreArtifact(b,id,claim.attempt_id,artifact_bytes);\n     if(output.error)error=output.error;else result.artifact=output.artifact;", "const output=program.inputs.artifact==='binary'?await rrStoreBinary(b,artifact_bytes):await rrStoreArtifact(b,id,claim.attempt_id,artifact_bytes);\n     if(output.error)error=output.error;else if(output.binary_artifact)result.binary_artifact=output.binary_artifact;else result.artifact=output.artifact;"),
  ("Object.keys(opts).some(k=>!['fuel','artifact','dependency_ids'].includes(k))||\n    opts.artifact!==undefined&&opts.artifact!=='png'||", "Object.keys(opts).some(k=>!['fuel','artifact','dependency_ids','retain_result'].includes(k))||\n    opts.retain_result!==undefined&&typeof opts.retain_result!=='boolean'||\n    opts.artifact!==undefined&&!['png','binary'].includes(opts.artifact)||"),
  ("   const j=rrFind(state,known.id);\n   if(j&&", "   const j=rrFind(state,known.id)??await rrReadArchived(b,known);\n   if(j&&"),
  ("['request_id','project_id','dependency_id','entry_module','argv'].includes(k)", "['request_id','project_id','dependency_id','entry_module','argv','inputs','dataset'].includes(k)"),
  ("   project={project_id:a.project_id,", PROJECT_DATASET+"   project={project_id:a.project_id,"),
  ("a={request_id:a.request_id,code:l1ProjectProgram(project),language:'site-wasi-python'};", "a={request_id:a.request_id,code:l1ProjectProgram(project),inputs:opts,language:'site-wasi-python'};"),
  ("    if(known)return known.fingerprint===fingerprint?rrLostReceipt(known):{code:'idempotency_conflict'};", "    if(known){if(known.fingerprint!==fingerprint)return {code:'idempotency_conflict'};const archived=await rrReadArchived(b,known);return archived?{...rrInfo(archived),dispatch:'not_needed'}:rrLostReceipt(known);}"),
  ("  if(Object.keys(a).some(k=>k!=='job_id'))return {code:'invalid_input'};\n  if(name==='runner_continue')return await rrRun(b,a.job_id,sitePython);\n  const {state}=await rrRead(b),j=rrFind(state,a.job_id);\n  if(name==='runner_artifact_read')return await rrReadArtifact(b,j);\n  const retained=state.requests.find(x=>x.id===a.job_id);",
   "  if(name==='runner_binary_read'){\n   if(Object.keys(a).some(k=>!['job_id','offset','length'].includes(k))||!Number.isSafeInteger(a.offset)||a.offset<0||!Number.isSafeInteger(a.length)||a.length<1||a.length>8192)return {code:'invalid_artifact_range'};\n  }else if(Object.keys(a).some(k=>k!=='job_id'))return {code:'invalid_input'};\n  if(name==='runner_continue')return await rrRun(b,a.job_id,sitePython);\n  const {state}=await rrRead(b),retained=state.requests.find(x=>x.id===a.job_id);\n  const j=rrFind(state,a.job_id)??await rrReadArchived(b,retained);\n  if(name==='runner_artifact_read')return await rrReadArtifact(b,j);\n  if(name==='runner_binary_read')return await rrReadBinary(b,j,a.offset,a.length);"),
 ],
 "fixtures/site-wasi/site-wasi-runtime.mjs": [
  ("if(dependencyFiles===undefined)fds.push(new PreopenDirectory('/work',[['dataset.bin',new File(datasetBytes,{readonly:true})]]));", "if(dependencyFiles===undefined&&projectFiles===undefined)fds.push(new PreopenDirectory('/work',[['dataset.bin',new File(datasetBytes,{readonly:true})]]));"),
  ("  if(projectFiles!==undefined){\n   if(workspaceFiles||datasetBytes||", "  let projectEntries=[];\n  if(projectFiles!==undefined){\n   if(workspaceFiles||"),
  ("   fds.push(new PreopenDirectory('/work',files));\n  }\n  if(dependencyFiles!==undefined){\n   if(workspaceFiles||projectFiles||", "   projectEntries=files;\n   if(dependencyFiles===undefined){\n    if(datasetBytes!==undefined)files.push(['dataset.bin',new File(datasetBytes,{readonly:true})]);\n    fds.push(new PreopenDirectory('/work',files));\n   }\n  }\n  if(dependencyFiles!==undefined){\n   if(workspaceFiles||projectEntries.length>1||"),
  ("   if(datasetBytes!==undefined)entries.push(['dataset.bin',new File(datasetBytes,{readonly:true})]);", "   entries.push(...projectEntries);\n   if(datasetBytes!==undefined)entries.push(['dataset.bin',new File(datasetBytes,{readonly:true})]);"),
  ("const optIn=artifact==='png';", "const optIn=artifact==='png'||artifact==='binary';"),
 ],
 "runner-diagnostics.mjs": [
  ("  dataset_dependencies:{tool:'runner_dataset_run',input:'inputs.dependency_ids',guest_range_bytes:262144,read_only:true,artifact:'png'},", "  dataset_dependencies:{tool:'runner_dataset_run',input:'inputs.dependency_ids',guest_range_bytes:262144,read_only:true,artifact:'png_or_binary'},\n  general_execution:{project_inputs:true,project_dataset_range:true,dependency_ids:3,artifact:{type:'binary',max_bytes:65536,read_tool:'runner_binary_read',read_range_bytes:8192,content_addressed_dataset:true},result_retention:{opt_in:'inputs.retain_result',archive_new_wasi_only:true,requires_retained_request:true,storage_lifetime:'site_storage_policy',historical_backfill:false}},"),
 ],
}


def apply(root, check=False):
    root = Path(root)
    changes = []
    for name, replacements in PATCHES.items():
        path = root / name
        src = path.read_text(encoding="utf-8")
        for old,new in replacements:
            if src.count(old)!=1 or new in src:
                raise ValueError("unexpected source or already applied: "+name+" "+old[:100])
            src=src.replace(old,new,1)
        changes.append((path,src))
    if not check:
        for path,src in changes:
            path.write_text(src,encoding="utf-8")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("restored_directory",type=Path)
    p.add_argument("--check",action="store_true")
    a=p.parse_args()
    apply(a.restored_directory,a.check)
    print("general execution source check passed" if a.check else "local general execution candidate patched")
