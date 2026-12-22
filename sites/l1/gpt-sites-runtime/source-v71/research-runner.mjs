import {runNumeric} from './numeric.mjs';
import {runL1Script} from './l1-script.mjs';
import {l1MultipartProbe} from './multipart-probe.mjs';
import {l1RunnerCapabilities,l1FailureDiagnostic} from './runner-diagnostics.mjs';
import {l1TransferCall,l1TransferTools,l1DatasetSize,l1DatasetRange} from './transfer-session.mjs';
import {l1ProjectEntry,l1ProjectProgram,l1InlineDependencyProgram,l1LoadBundle,l1LoadDirectory,l1DirectoryLimit} from './project-bundle.mjs';
const rrkey='research-runner/v1/state.json', rrlease=15000, rrretention=24*60*60*1000;
const rrid=/^[a-f0-9]{32}$/, rrreq=/^[a-zA-Z0-9_-]{1,80}$/;
const rrCode={type:'string',maxLength:1024}, rrWasiBytes=16384;
const rrWorkspaceKey='research-runner/v1/workspace.json', rrWorkspaceMax=48*1024;
const rrFileName=/^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$/;
const rrFileHash=/^[a-f0-9]{64}$/;
const rrFileField={type:'string',pattern:rrFileName.source};
const rrHashField={type:'string',pattern:rrFileHash.source};
const rrDatasetPrefix='research-runner/v1/datasets/', rrDatasetPutMax=256*1024, rrDatasetRangeMax=256*1024;
const rrDatasetKey=id=>rrDatasetPrefix+id;
const rrDatasetHash=async bytes=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),n=>n.toString(16).padStart(2,'0')).join('');
const rrWasiCode={type:'string',maxLength:rrWasiBytes,description:'Python source, up to 16 KiB of UTF-8'};
const rrinputs={type:'object',maxProperties:16};
const rrJobId={type:'string',pattern:'^[a-f0-9]{32}$'};
const rrSchema=(properties,required)=>({type:'object',properties,required,additionalProperties:false});
const rrSelect=rrSchema({job_id:rrJobId},['job_id']);
const rrTool=(name,description,inputSchema,readOnlyHint)=>({name,title:name,description,inputSchema,
 annotations:{readOnlyHint,openWorldHint:false,destructiveHint:false,idempotentHint:true}});
export const researchTools=[
 ...l1TransferTools,
 rrTool('runner_submit','Queue a short numerical program on the owner-only L1 Site. One active job. Choose language: numeric for expressions or l1-script for bounded scripts. Use runner_submit_site_wasi for in-Site Python. No host shell or network. Use a unique request_id for each program. Returns job_id and dispatch.',rrSchema({request_id:{type:'string',pattern:'^[a-zA-Z0-9_-]{1,80}$'},code:rrCode,inputs:rrinputs,language:{type:'string',enum:['numeric','l1-script']}},['request_id','code']),false),
 rrTool('runner_submit_site_python','Queue numerical Python INSIDE this L1 Site. Supports loops, functions, print, and a limited NumPy interface for bounded vectors. No file access, network, shell or arbitrary imports. Read runner_result with returned job_id.',rrSchema({request_id:{type:'string',pattern:'^[a-zA-Z0-9_-]{1,80}$'},code:rrCode,inputs:rrinputs},['request_id','code']),false),
 rrTool('runner_submit_site_wasi','Queue up to 16 KiB of UTF-8 CPython source INSIDE L1 using WASI. Supports Python forms such as classes and comprehensions and a bundled portable standard library plus NumPy 2.5.4, mpmath 1.3.0, svgwrite 1.4.3, SymPy 1.14.0 and a SciPy 1.18.1 subset for linear algebra, special functions, integration, initial-value ODEs and small-scale optimization (see runner_capabilities). No shell, network, runtime package installation or access to Site storage. Optional inputs.dependency_ids selects up to three registered immutable pure-Python ZIPs for ordinary import without rebuilding the site. Optional inputs.directory_dependency_id selects one verified read-only pure-Python directory snapshot, using one of the three dependency slots. Optional inputs.fuel lowers the WASI budget. Set inputs.artifact to png or binary (default 64 KiB; binary inputs.artifact_limit up to 262144 bytes), or inputs.outputs for up to four required named binary streams (max 262144 bytes each, aggregate 1 MiB; L1_OUTPUT_FDS JSON). Optional inputs.datasets selects up to four hash-verified named ranges at /work/input-NAME.bin; inputs.retain_result=true opts into archived result recovery; emit it with os.write(int(os.environ["L1_ARTIFACT_FD"]), png_bytes). For bounded in-Site NumPy matrix operations, use inputs.profile="numpy" with optional inputs.data for plain numeric inputs; it uses a separate engine and supports only the numerical profile. Read runner_result with returned job_id.',rrSchema({request_id:{type:'string',pattern:'^[a-zA-Z0-9_-]{1,80}$'},code:rrWasiCode,inputs:rrinputs},['request_id','code']),false),
 rrTool('runner_workspace_put','Save a private UTF-8 experiment file in L1. To replace an existing file, pass its current expected_sha256. Maximum 8 KiB per file. Files are readable by WASI only when a workspace run explicitly selects them.',rrSchema({name:rrFileField,content:{type:'string',maxLength:8192},expected_sha256:rrHashField},['name','content']),false),
 rrTool('runner_workspace_list','List private L1 experiment filenames, sizes and version hashes without reading contents.',rrSchema({},[]),true),
 rrTool('runner_workspace_read','Read the current UTF-8 text and SHA-256 of one private L1 experiment file.',rrSchema({name:rrFileField},['name']),true),
 rrTool('runner_workspace_run','Queue a .py workspace file and up to five additional files by exact SHA-256. Python reads only this snapshot under /work. runner_result returns traceback and exit code if it fails. To retry after a fix, submit the new hash with a new request_id.',rrSchema({request_id:{type:'string',pattern:rrreq.source},entry:rrSchema({name:rrFileField,sha256:rrHashField},['name','sha256']),files:{type:'array',maxItems:5,items:rrSchema({name:rrFileField,sha256:rrHashField},['name','sha256'])}},['request_id','entry']),false),
 rrTool('runner_dataset_multipart_probe','Fixed owner-only diagnostic: save one synthetic part, then resume and check the final checksum. No user or external data. Actions start, status, finish.',rrSchema({action:{type:'string',enum:['start','status','finish']}},['action']),false),
 rrTool('runner_dataset_put','Save up to 256 KiB of base64-encoded binary input privately in L1. Returns immutable dataset_id (SHA-256) and bytes.',rrSchema({base64:{type:'string',minLength:4,maxLength:349528},expected_sha256:rrHashField},['base64']),false),
 rrTool('runner_dataset_run','Queue Python in L1 with an explicit byte range of a saved dataset. The selected range is read-only at /work/dataset.bin. Offset is zero-based, length is 1–262144 bytes. No other dataset bytes are loaded. Optional inputs.dependency_ids selects up to three pinned ZIPs; fuel, PNG/binary artifact and result retention options match inline WASI.',rrSchema({request_id:{type:'string',pattern:rrreq.source},code:rrWasiCode,dataset_id:rrHashField,offset:{type:'integer',minimum:0},length:{type:'integer',minimum:1,maximum:rrDatasetRangeMax},inputs:rrinputs},['request_id','code','dataset_id','offset','length']),false),
 rrTool('runner_recovery_probe','Owner-only fixed diagnostic on a separate job ledger. No user programs or production job slots. Steps prepare, recover, or before_launch.',rrSchema({step:{type:'string',enum:['prepare','recover','before_launch']}},['step']),false),
 rrTool('runner_project_run','Run a Python module from an immutable project ZIP, with a legacy dependency ZIP or inputs.dependency_ids, plus an optional read-only dataset range or inputs.datasets (up to four named ranges). Each ZIP at most 256 KiB. No native extensions or package installation. Supply a new request_id.',rrSchema({request_id:{type:'string',pattern:rrreq.source},project_id:rrHashField,dependency_id:rrHashField,entry_module:{type:'string',maxLength:100},argv:{type:'array',maxItems:12,items:{type:'string',maxLength:256}},inputs:rrinputs,dataset:rrSchema({dataset_id:rrHashField,offset:{type:'integer',minimum:0},length:{type:'integer',minimum:1,maximum:rrDatasetRangeMax}},['dataset_id','offset','length'])},['request_id','project_id','entry_module']),false),
 rrTool('runner_capabilities','Read L1 runtime, bundled library versions, implementation limits, and known unsupported features without launching a job.',rrSchema({},[]),true),
 rrTool('runner_status','Read job state without starting or finishing work. If slot_held or recovery_reason is present (including retired_external_python, unrecognized_active_job and pinned_runtime_unavailable), do not start or resubmit. Reconcile in the owning build. Otherwise continue only a verified queued job by its original ID.',rrSelect,true),
 rrTool('runner_request_receipt','Read the owner-only receipt by the original request_id if the submit reply was lost. Optional expected_fingerprint must match the ledger. Never dispatches or starts a job. Use the recovered job_id for runner_result. Not found is not proof a new submit is safe.',rrSchema({request_id:{type:'string',pattern:rrreq.source},expected_fingerprint:rrHashField},['request_id']),true),
 rrTool('runner_result','Read completed result, timing and optional artifact metadata without starting work.',rrSelect,true),
 rrTool('runner_artifact_read','Read a completed job’s opted-in image/png as a binary MCP resource. Owner only; never starts a job.',rrSelect,true),
 rrTool('runner_binary_read','Read up to 8192 bytes of a completed binary artifact by job ID; verify the returned hashes. No job starts.',rrSchema({job_id:rrJobId,offset:{type:'integer',minimum:0},length:{type:'integer',minimum:1,maximum:8192}},['job_id','offset','length']),true),
 rrTool('runner_output_read','Read up to 8192 bytes of a completed named binary output by job ID and name. Verify returned hashes; no job starts.',rrSchema({job_id:rrJobId,name:{type:'string',pattern:'^[a-z0-9][a-z0-9_-]{0,31}$'},offset:{type:'integer',minimum:0},length:{type:'integer',minimum:1,maximum:8192}},['job_id','name','offset','length']),true),
 rrTool('runner_continue','Continue an eligible queued Site job by its original ID. A running job can publish only its matching terminal receipt. Never resubmit a held job. This does not create another job.',rrSelect,false),
];
const rrNew=()=>crypto.randomUUID().replaceAll('-','');
const rrRequestHistoryMax=2048;
const rrRecovery=j=>j?.state==='running'&&j.lease_until<=Date.now();
const rrState=j=>rrRecovery(j)?'recovery_required':j.state;
// The queue is owned by its original build. Report a hold without changing the ledger.
const rrHold=recovery_reason=>({recovery_reason,slot_held:true,safe_to_retry:false,automatically_replayed:false});
function rrPinnedHold(j){
 if(!j||!['queued','running'].includes(j.state))return null;
 if(j.language==='python')return rrHold('retired_external_python');
 const unknown=()=>rrHold('unrecognized_active_job');
 let p;try{p=JSON.parse(j.payload);}catch{return unknown();}
 if(!p||typeof p.code!=='string'||!p.code.trim())return unknown();
 if(p.language==='python')return rrHold('retired_external_python');
 if(p.language===undefined||p.language==='l1-script'){
  if(j.language!==undefined||j.execution_manifest)return unknown();
 }else{
  const m=j.execution_manifest;
  if(!rrIsSitePy(p.language)||p.language!==j.language||
     m?.schema!=='l1.execution/v1'||m.runtime!==p.language||
     m.request_fingerprint!==j.fingerprint)return unknown();
  if(m.runtime_build!==rrBuild())return rrHold('pinned_runtime_unavailable');
 }
 if(j.state==='queued'&&(j.attempt_id!==undefined||j.started_at!==undefined||
    j.start_committed_at!==undefined||j.lease!==undefined||j.lease_until!==undefined))return unknown();
 return null;
}
const rrRequestMeta=j=>({request_id:j.request_id,id:j.id,fingerprint:j.fingerprint,submitted_at:j.submitted_at});
const rrLostReceipt=j=>({site:'L1',job_id:j.id,state:'result_not_retained',submitted_at:j.submitted_at,dispatch:'not_needed',automatically_replayed:false});
const rrInfo=(j,withResult=false)=>({site:'L1',job_id:j.id,state:rrState(j),submitted_at:j.submitted_at,
 ...(j.attempt_id?{attempt_id:j.attempt_id,start_committed_at:j.start_committed_at}:{}),
 ...(j.stop_observed===true?{stop_observed:true}:{}),
 ...(j.execution_manifest?{execution_manifest:j.execution_manifest}:{}),
 ...(rrRecovery(j)?{recovery_reason:'stop_not_confirmed',slot_held:true,automatically_replayed:false}:{}),
 ...rrPinnedHold(j),
 ...(j.started_at?{started_at:j.started_at}:{}),...(j.finished_at?{finished_at:j.finished_at}:{}),
 ...(j.error?{error:j.error}:{}),...(j.state==='failed'&&withResult?{diagnostic:l1FailureDiagnostic(j)}:{}),...(j.language?{language:j.language}:{}),...(j.file_versions?{file_versions:j.file_versions}:{}),...(withResult&&j.result?{result:j.result}:{})});
const rrBuild=()=>typeof l1BuildRuntimeDigest==='string'?l1BuildRuntimeDigest:'local-development';
const rrIsSitePy=language=>['site-python','site-wasi-python','site-numpy-profile'].includes(language);
async function rrExecManifest(a,versions,dataset,fingerprint,project){
 if(!rrIsSitePy(a.language))return null;
 const wasi=a.language==='site-wasi-python';
 return {schema:'l1.execution/v1',runtime:a.language,runtime_build:rrBuild(),request_fingerprint:fingerprint,
  source_sha256:await rrSha(a.code),source_bytes:rrBytes(a.code),file_versions:versions??[],
  ...(wasi&&a.inputs?.artifact==='png'?{artifact:{mime_type:'image/png',max_bytes:65536}}:{}),
  ...(wasi&&a.inputs?.artifact==='binary'?{artifact:{mime_type:'application/octet-stream',max_bytes:a.inputs.artifact_limit??65536}}:{}),
  ...(wasi&&a.inputs?.outputs?{outputs:a.inputs.outputs.map(x=>({name:x.name,mime_type:'application/octet-stream',max_bytes:x.max_bytes}))}:{}),
  ...(wasi&&a.inputs?.retain_result===true?{result_retention:'archived'}:{}),
  ...(project?{project}:{}),
  ...(wasi&&a.inputs?.dependency_ids?.length?{dependency_ids:a.inputs.dependency_ids}:{}),
  ...(wasi&&a.inputs?.directory_dependency_id?{directory_dependency_id:a.inputs.directory_dependency_id}:{}),
  ...(dataset?{dataset:{dataset_id:dataset.id,offset_bytes:dataset.offset,length_bytes:dataset.length}}:{}),
  ...(wasi&&a.inputs?.datasets?{datasets:a.inputs.datasets.map(f=>({name:f.name,dataset_id:f.dataset_id,offset_bytes:f.offset,length_bytes:f.length,sha256:f.sha256}))}:{}),
  ...(wasi?{python_version:'3.15.2',abi:'wasi_snapshot_preview1',limits:{fuel:a.inputs?.fuel??650000000,guest_linear_memory_bytes:100663296,stdout_bytes:4000,stderr_bytes:2000}}:{})};
}
async function rrRead(b){
 const x=await b.get(rrkey);
 if(!x)return {state:{active:null,past:[],requests:[]},etag:null};
 const state=await x.json();
 state.requests??=[state.active,...state.past].filter(j=>j?.request_id&&j?.fingerprint).map(rrRequestMeta);
 return {state,etag:x.etag};
}
async function rrWrite(b,s,etag){
 return b.put(rrkey,JSON.stringify(s),{onlyIf:new Headers(etag?{'If-Match':'"'+etag+'"'}:{'If-None-Match':'*'})});
}
function rrFind(s,id){return s.active?.id===id?s.active:s.past.find(j=>j.id===id&&Date.now()-j.finished_at<rrretention);}
function rrResume(j){return j.state==='queued'&&!rrPinnedHold(j);}
function rrDispatch(ctx,b,j,sitePython){
 if(!rrResume(j))return 'not_needed';
 if(typeof ctx?.waitUntil!=='function')return 'resume_required';
 const task=new Promise(resolve=>setTimeout(resolve,1)).then(()=>rrRun(b,j.id,sitePython)).catch(()=>{});
 try{ctx.waitUntil(task);return 'wait_until';}
 catch{return 'resume_required';}
}
const rrTerminalKey=(id,attempt)=>'research-runner/v1/terminal/'+id+'/'+attempt+'.json';
const rrArtifactMax=65536, rrPNG='image/png';
const rrArtifactKey=(id,attempt,sha)=>'research-runner/v1/artifacts/'+id+'/'+attempt+'/'+sha;
function rrPngInfo(data){
 if(!(data instanceof Uint8Array)||data.length<45||data.length>rrArtifactMax)return null;
 const view=new DataView(data.buffer,data.byteOffset,data.byteLength);
 if(view.getUint32(0)!==0x89504e47||view.getUint32(4)!==0x0d0a1a0a||view.getUint32(8)!==13||view.getUint32(12)!==0x49484452)return null;
 const width=view.getUint32(16), height=view.getUint32(20);
 if(!width||!height||width*height>1048576||width>2048||height>2048||view.getUint32(data.length-12)!==0||view.getUint32(data.length-8)!==0x49454e44)return null;
 return {width,height};
}
async function rrStoreArtifact(b,id,attempt,data){
 const dimensions=rrPngInfo(data);if(!dimensions)return {error:'artifact_invalid_png'};
 const sha256=await rrDatasetHash(data);
 try{
  const key=rrArtifactKey(id,attempt,sha256);
  const committed=await b.put(key,data,{onlyIf:new Headers({'If-None-Match':'*'}),sha256,httpMetadata:{contentType:rrPNG}});
  if(!committed||committed.size!==undefined&&committed.size!==data.length)return {error:'artifact_storage_failed'};
 }catch{return {error:'artifact_storage_failed'};}
 return {artifact:{filename:'plot.png',mime_type:rrPNG,bytes:data.length,sha256,...dimensions}};
}
async function rrReadArtifact(b,j){
 if(!j)return {code:'unknown_job'};
 if(!['succeeded','failed'].includes(j.state))return {code:'artifact_not_ready'};
 const m=j.result?.artifact;
 if(j.state!=='succeeded'||j.stop_observed!==true||!m||!rrid.test(j.attempt_id??'')||
    !rrFileHash.test(m.sha256??'')||m.filename!=='plot.png'||m.mime_type!==rrPNG||
    !Number.isSafeInteger(m.bytes)||m.bytes<45||m.bytes>rrArtifactMax)return {code:'artifact_unavailable'};
 const saved=await b.get(rrTerminalKey(j.id,j.attempt_id));
 if(!saved)return {code:'artifact_unavailable'};
 const receipt=await saved.json();const rm=receipt.outcome?.result?.artifact;
 if(receipt.job_id!==j.id||receipt.attempt_id!==j.attempt_id||receipt.stop_observed!==true||
    receipt.outcome?.state!=='succeeded'||receipt.finished_at!==j.finished_at||
    !rm||['filename','mime_type','bytes','sha256','width','height'].some(k=>rm[k]!==m[k]))return {code:'artifact_unavailable'};
 const object=await b.get(rrArtifactKey(j.id,j.attempt_id,m.sha256));
 if(!object)return {code:'artifact_unavailable'};
 if(object.size!==m.bytes){await object.body?.cancel();return {code:'artifact_integrity_mismatch'};}
 const data=new Uint8Array(await object.arrayBuffer());
 const dimensions=rrPngInfo(data);
 if(data.length!==m.bytes||!dimensions||dimensions.width!==m.width||dimensions.height!==m.height||
    await rrDatasetHash(data)!==m.sha256)return {code:'artifact_integrity_mismatch'};
 let raw='';for(let i=0;i<data.length;i+=8192)raw+=String.fromCharCode(...data.subarray(i,i+8192));
 return {job_id:j.id,attempt_id:j.attempt_id,...m,blob:btoa(raw)};
}
const rrArchiveKey=id=>'research-runner/v1/archived-result/'+id+'.json';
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
const rrBinaryMax=262144;
async function rrStoreBinary(b,data,limit=65536){
 if(!Number.isSafeInteger(limit)||limit<1||limit>rrBinaryMax||!(data instanceof Uint8Array)||!data.length||data.length>limit)return {error:'binary_artifact_size'};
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
async function rrReadBinary(b,j,offset,length,name){
 if(!j)return {code:'unknown_job'};
 const named=name!==undefined;
 const m=named?j.result?.binary_outputs?.find(x=>x.name===name):j.result?.binary_artifact;
 const limit=named?j.execution_manifest?.outputs?.find(x=>x.name===name)?.max_bytes:(j.execution_manifest?.artifact?.max_bytes??65536);
 if(!Number.isSafeInteger(limit)||limit<1||limit>rrBinaryMax)return {code:'artifact_unavailable'};
 if(j.state!=='succeeded'||j.stop_observed!==true||!m||!rrid.test(j.attempt_id??'')||
    !rrFileHash.test(m.sha256??'')||m.dataset_id!==m.sha256||m.mime_type!=='application/octet-stream'||
    !Number.isSafeInteger(m.bytes)||m.bytes<1||m.bytes>rrBinaryMax||m.bytes>limit)return {code:'artifact_unavailable'};
 if(offset>m.bytes-length)return {code:'invalid_artifact_range'};
 const o=await b.get(rrTerminalKey(j.id,j.attempt_id));if(!o)return {code:'artifact_unavailable'};
 const r=await o.json();
 if(r.job_id!==j.id||r.attempt_id!==j.attempt_id||r.stop_observed!==true||r.finished_at!==j.finished_at||
    r.outcome?.state!=='succeeded'||JSON.stringify(named?r.outcome?.result?.binary_outputs?.find(x=>x.name===name):r.outcome?.result?.binary_artifact)!==JSON.stringify(m))
  return {code:'artifact_unavailable'};
 let data;try{data=await l1LoadBundle(b,m.sha256)}catch{return {code:'artifact_integrity_mismatch'}}
 if(data.length!==m.bytes)return {code:'artifact_integrity_mismatch'};
 const part=data.subarray(offset,offset+length);
 return {...m,job_id:j.id,attempt_id:j.attempt_id,offset,length,chunk_sha256:await rrDatasetHash(part),
  base64:btoa(String.fromCharCode(...part))};
}
async function rrPublishTerminal(b,id,attempt){
 for(let n=0;n<3;n++){
  const cur=await rrRead(b), j=rrFind(cur.state,id);
  if(!j)return {code:'unknown_job'};
  if(j!==cur.state.active||j.state!=='running'||j.attempt_id!==attempt||rrPinnedHold(j))return rrInfo(j);
  const staged=await b.get(rrTerminalKey(id,attempt));
  if(!staged)return rrInfo(j);
  const r=await staged.json();
  if(r.job_id!==id||r.attempt_id!==attempt||r.stop_observed!==true||!['succeeded','failed'].includes(r.outcome?.state))
   return {job_id:id,code:'terminal_receipt_mismatch'};
  const {lease,lease_until,payload,...kept}=j;
  const done={...kept,...r.outcome,finished_at:r.finished_at,stop_observed:true};
  if(done.execution_manifest?.result_retention==='archived')await rrArchiveTerminal(b,done);
  const past=[done,...cur.state.past.filter(x=>Date.now()-x.finished_at<rrretention)].slice(0,24);
  if(await rrWrite(b,{...cur.state,active:null,past},cur.etag))return rrInfo(done);
 }
 return {job_id:id,code:'checkpoint_changed'};
}
async function rrRun(b,id,sitePython){
 const {state,etag}=await rrRead(b);const j=rrFind(state,id);
 if(!j)return {code:'unknown_job'};
 if(j===state.active&&rrPinnedHold(j))return rrInfo(j);
 if(j===state.active&&j.state==='running'&&j.attempt_id)return rrPublishTerminal(b,id,j.attempt_id);
 if(j!==state.active||!rrResume(j))return rrInfo(j);
 const claim={...j,state:'running',attempt_id:rrNew(),start_committed_at:Date.now(),started_at:Date.now(),lease_until:Date.now()+(['site-python','site-wasi-python','site-numpy-profile'].includes(j.language)?45000:rrlease),lease:rrNew()};
 if(!await rrWrite(b,{...state,active:claim},etag))return {job_id:id,code:'checkpoint_changed'};
 let outcome;
 const program=JSON.parse(claim.payload);
 try{
  if(program.project){
   const p=program.project;
   program.projectFiles=[{name:'project.zip',data:await l1LoadBundle(b,p.project_id)}];
   if(p.dependency_id)program.projectFiles.push({name:'dependencies.zip',data:await l1LoadBundle(b,p.dependency_id)});
  }
  if(program.language==='site-wasi-python'&&(program.inputs?.dependency_ids?.length||program.inputs?.directory_dependency_id)){
   const ids=program.inputs.dependency_ids??[];
   program.dependencyFiles=[];
   for(let i=0;i<ids.length;i++)
    program.dependencyFiles.push({name:`dependency-${i}.zip`,data:await l1LoadBundle(b,ids[i])});
   if(program.inputs.directory_dependency_id)program.directoryFiles=await l1LoadDirectory(b,program.inputs.directory_dependency_id);
   program.dependencyBootstrap=l1InlineDependencyProgram(ids.length,!!program.directoryFiles);
  }
  if(program.dataset){
   const {id,offset,length}=program.dataset;
   const bytes=await l1DatasetRange(b,id,offset,length);
   if(!bytes)throw Error('dataset_range_mismatch');
   program.datasetBytes=bytes;
  }
  if(program.language==='site-wasi-python'&&program.inputs?.datasets!==undefined){
   const refs=program.inputs.datasets;
   if(rrNamedInputsError(refs)||program.dataset||program.workspaceFiles)throw Error('invalid_named_inputs');
   program.datasetFiles=[];
   for(const f of refs){
    const bytes=await l1DatasetRange(b,f.dataset_id,f.offset,f.length);
    if(!bytes||bytes.byteLength!==f.length||await rrDatasetHash(bytes)!==f.sha256)throw Error('dataset_range_mismatch');
    program.datasetFiles.push({name:f.name,data:bytes});
   }
  }
  if(['site-python','site-wasi-python','site-numpy-profile'].includes(program.language)){
   const ran=sitePython?await sitePython(program):{exit_code:1,stdout:'',stderr:'site_python_unavailable',runtime:'site_worker',language:'site-python'};
   const {artifact_bytes,artifact_error,output_bytes,...result}=ran;
   const opted=program.language==='site-wasi-python'&&['png','binary'].includes(program.inputs?.artifact);
   let error=artifact_error||(result.exit_code===0?null:(result.termination||result.stderr||'site_python_error'));
   if(!error&&opted){
    if(!(artifact_bytes instanceof Uint8Array)||!artifact_bytes.length)error='artifact_missing';
    else {
     const output=program.inputs.artifact==='binary'?await rrStoreBinary(b,artifact_bytes,program.inputs.artifact_limit??65536):await rrStoreArtifact(b,id,claim.attempt_id,artifact_bytes);
     if(output.error)error=output.error;else if(output.binary_artifact)result.binary_artifact=output.binary_artifact;else result.artifact=output.artifact;
    }
   }
   if(!error&&program.inputs?.outputs!==undefined&&program.language==='site-wasi-python'){
    const specs=program.inputs.outputs;
    if(rrOutputsError(specs)||!Array.isArray(output_bytes)||output_bytes.length!==specs.length||
       output_bytes.some((x,i)=>x?.name!==specs[i].name||!(x.data instanceof Uint8Array)||!x.data.length||x.data.length>specs[i].max_bytes)){
     error='artifact_missing_or_invalid';
    }else{
     const items=[];
     for(let i=0;i<specs.length;i++){
      const saved=await rrStoreBinary(b,output_bytes[i].data,specs[i].max_bytes);
      if(saved.error){error=saved.error;break;}
      items.push({name:specs[i].name,...saved.binary_artifact});
     }
     if(!error)result.binary_outputs=items;
    }
   }
   outcome={state:error?'failed':'succeeded',result,...(error?{error}:{})};
  }else outcome={state:'succeeded',result:program.language==='l1-script'?runL1Script(program.code,program.inputs):runNumeric(program)};
 }
 catch(e){const code=String(e?.message??'');outcome={state:'failed',error:/^(dataset_(not_found|range_mismatch)|project_bundle_(unavailable|integrity)|directory_bundle_(unavailable|integrity|format)|runtime_archive_unavailable|runtime_part_(missing|size_mismatch)|runtime_plot_assets_unavailable)$/.test(code)?code:program.language==='l1-script'&&/^script_[a-z_]+$/.test(code)?code:'unsupported_or_invalid_program',...(program.language==='l1-script'?{result:{exit_code:1}}:{})};}
 const finished=Date.now();
 // Reaching this point means the only synchronous guest call returned or threw.
 // Persist terminal output first; only then publish it and release the slot.
 await b.put(rrTerminalKey(id,claim.attempt_id),JSON.stringify({job_id:id,attempt_id:claim.attempt_id,
  stop_observed:true,finished_at:finished,outcome}),{onlyIf:new Headers({'If-None-Match':'*'})});
 return rrPublishTerminal(b,id,claim.attempt_id);
}
const rrBytes=s=>new TextEncoder().encode(s).length;
const rrSha=async s=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s))),x=>x.toString(16).padStart(2,'0')).join('');
const rrMeta=({name,sha256,bytes})=>({name,sha256,bytes});
async function rrWorkspaceRead(bucket){
 const x=await bucket.get(rrWorkspaceKey);return x?{files:(await x.json()).files,etag:x.etag}:{files:[],etag:null};
}
async function rrWorkspace(bucket,name,a){
 if(name==='runner_workspace_list'){
  if(Object.keys(a).length)return {code:'invalid_input'};
  return {files:(await rrWorkspaceRead(bucket)).files.map(rrMeta)};
 }
 if(typeof a.name!=='string'||!rrFileName.test(a.name))return {code:'invalid_filename'};
 if(name==='runner_workspace_read'){
  if(Object.keys(a).some(k=>k!=='name'))return {code:'invalid_input'};
  const file=(await rrWorkspaceRead(bucket)).files.find(f=>f.name===a.name);
  return file?{...rrMeta(file),content:file.content}:{code:'file_not_found'};
 }
 if(Object.keys(a).some(k=>!['name','content','expected_sha256'].includes(k))||
    typeof a.content!=='string'||a.content.includes('\u0000')||
    a.expected_sha256!==undefined&&(typeof a.expected_sha256!=='string'||!rrFileHash.test(a.expected_sha256)))return {code:'invalid_input'};
 const bytes=rrBytes(a.content);
 if(bytes>8192)return {code:'file_too_large',max_bytes:8192};
 const sha256=await rrSha(a.content);
 for(let attempt=0;attempt<3;attempt++){
  const {files,etag}=await rrWorkspaceRead(bucket);
  const prior=files.find(f=>f.name===a.name);
  if(prior?.sha256===sha256)return {status:'unchanged',...rrMeta(prior)};
  if(prior?.sha256!==a.expected_sha256)return {code:'file_revision_conflict',current:prior?rrMeta(prior):null};
  const file={name:a.name,sha256,bytes,content:a.content};
  const next=[...files.filter(f=>f.name!==file.name),file];
  if(next.length>16||next.reduce((n,f)=>n+f.bytes,0)>rrWorkspaceMax)return {code:'workspace_limit'};
  const onlyIf=new Headers(etag?{'If-Match':'"'+etag+'"'}:{'If-None-Match':'*'});
  if(await bucket.put(rrWorkspaceKey,JSON.stringify({files:next}),{onlyIf}))return {status:prior?'replaced':'created',...rrMeta(file)};
 }
 return {code:'workspace_modified'};
}
async function rrSnapshot(bucket,a){
 if(Object.keys(a).some(k=>!['request_id','entry','files'].includes(k))||typeof a.request_id!=='string'||!rrreq.test(a.request_id)||
    !a.entry||typeof a.entry.name!=='string'||!a.entry.name.endsWith('.py')||a.files!==undefined&&!Array.isArray(a.files)||
    (a.files?.length??0)>5)return {code:'invalid_input'};
 const refs=[a.entry,...(a.files??[])];
 if(refs.some(f=>!f||typeof f.name!=='string'||!rrFileName.test(f.name)||typeof f.sha256!=='string'||!rrFileHash.test(f.sha256)||Object.keys(f).some(k=>!['name','sha256'].includes(k)))||
    new Set(refs.map(f=>f.name)).size!==refs.length)return {code:'invalid_input'};
 const {files}=await rrWorkspaceRead(bucket);
 const selected=[];
 for(const ref of refs){
  const f=files.find(x=>x.name===ref.name);
  if(!f)return {code:'file_not_found',name:ref.name};
  if(f.sha256!==ref.sha256)return {code:'file_revision_conflict',current:rrMeta(f)};
  selected.push(f);
 }
 const entry=JSON.stringify('/work/'+a.entry.name);
 return {code:'import runpy, sys\nsys.path.insert(0, "/work")\nrunpy.run_path('+entry+', run_name="__main__")',
         files:selected.map(f=>({name:f.name,content:f.content})),versions:selected.map(rrMeta)};
}
async function rrRecoveryProbe(b,a,sitePython){
 if(Object.keys(a).length!==1||!['prepare','recover','before_launch'].includes(a.step))return {code:'invalid_probe_step'};
 const pre=a.step==='before_launch',scope='research-runner/v1/diagnostics/recovery-v1/'+(pre?'pre':'post')+'/';
 let terminalPersisted=false, cutApplied=false, calls=0;
 const testBucket={
  get:key=>b.get(scope+key),
  async put(key,data,options){
   if(pre&&key===rrkey&&JSON.parse(data).active?.state==='running'){
    const st=JSON.parse(data);st.active.lease_until=0;
    const result=await b.put(scope+key,JSON.stringify(st),options);
    if(result){cutApplied=true;throw Error('diagnostic_before_guest_start');}
    return result;
   }
   if(a.step==='prepare'&&terminalPersisted&&key===rrkey&&JSON.parse(data).active===null){
    cutApplied=true;throw Error('diagnostic_after_terminal_receipt');
   }
   const result=await b.put(scope+key,data,options);
   if(key.includes('/terminal/')&&result)terminalPersisted=true;
   return result;
  }
 };
 const exec=program=>{calls++;return sitePython(program);};
 const submit={request_id:'fixed-recovery-smoke',code:'print(17)'};
 const spec=await researchCall(testBucket,'runner_submit_site_wasi',submit,undefined,exec);
 if(!spec.job_id)return {code:'probe_setup_failed'};
 const j={job_id:spec.job_id};
 if((pre||a.step==='prepare')&&spec.state==='queued')await researchCall(testBucket,'runner_continue',j,undefined,exec);
 if(pre||a.step==='recover')await researchCall(testBucket,'runner_continue',j,undefined,exec);
 const receipt=await researchCall(testBucket,'runner_result',j,undefined,exec);
 const refused=pre?await researchCall(testBucket,'runner_submit_site_wasi',{...submit,request_id:'fixed-second-job'},undefined,exec):null;
 return {test_only:true,step:a.step,cut_applied_this_call:cutApplied,guest_calls_this_call:calls,terminal_persisted_this_call:terminalPersisted,receipt,...(refused?{new_job:refused}:{})};
}
function rrNamedInputsError(files){
 if(!Array.isArray(files)||files.length<1||files.length>4)return 'invalid_named_inputs';
 const names=new Set();
 for(const f of files){
  if(!f||typeof f!=='object'||Array.isArray(f)||Object.keys(f).some(k=>!['name','dataset_id','offset','length','sha256'].includes(k))||
     typeof f.name!=='string'||!/^[a-z0-9][a-z0-9_-]{0,31}$/.test(f.name)||names.has(f.name)||
     typeof f.dataset_id!=='string'||!rrFileHash.test(f.dataset_id)||typeof f.sha256!=='string'||!rrFileHash.test(f.sha256)||
     !Number.isSafeInteger(f.offset)||f.offset<0||!Number.isSafeInteger(f.length)||f.length<1||f.length>rrDatasetRangeMax||
     !Number.isSafeInteger(f.offset+f.length))return 'invalid_named_inputs';
  names.add(f.name);
 }
 return null;
}
function rrOutputsError(outputs){
 if(!Array.isArray(outputs)||outputs.length<1||outputs.length>4)return 'invalid_outputs';
 let total=0;const names=new Set();
 for(const f of outputs){
  if(!f||typeof f!=='object'||Array.isArray(f)||Object.keys(f).length!==2||
     typeof f.name!=='string'||!/^[a-z0-9][a-z0-9_-]{0,31}$/.test(f.name)||names.has(f.name)||
     !Number.isSafeInteger(f.max_bytes)||f.max_bytes<1||f.max_bytes>rrBinaryMax)return 'invalid_outputs';
  total+=f.max_bytes;names.add(f.name);
 }
 return total>1048576?'invalid_outputs':null;
}
function rrWasiOptionsError(opts){
 if(!opts||typeof opts!=='object'||Array.isArray(opts)||
    Object.keys(opts).some(k=>!['fuel','artifact','dependency_ids','directory_dependency_id','retain_result','datasets','artifact_limit','outputs'].includes(k))||
    opts.retain_result!==undefined&&typeof opts.retain_result!=='boolean'||
    opts.artifact!==undefined&&!['png','binary'].includes(opts.artifact)||
    opts.artifact_limit!==undefined&&(opts.artifact!=='binary'||!Number.isSafeInteger(opts.artifact_limit)||opts.artifact_limit<1||opts.artifact_limit>rrBinaryMax)||
    opts.fuel!==undefined&&(!Number.isInteger(opts.fuel)||opts.fuel<1||opts.fuel>650000000))return 'invalid_input';
 if(opts.dependency_ids!==undefined&&(!Array.isArray(opts.dependency_ids)||opts.dependency_ids.length>3||
    new Set(opts.dependency_ids).size!==opts.dependency_ids.length||
    opts.dependency_ids.some(id=>typeof id!=='string'||!rrFileHash.test(id))))return 'invalid_dependency_ids';
 if(opts.directory_dependency_id!==undefined&&(typeof opts.directory_dependency_id!=='string'||!rrFileHash.test(opts.directory_dependency_id)||
    (opts.dependency_ids?.length??0)>2||opts.dependency_ids?.includes(opts.directory_dependency_id)))return 'invalid_dependency_ids';
 if(opts.outputs!==undefined&&(opts.artifact!==undefined||opts.artifact_limit!==undefined||rrOutputsError(opts.outputs)))return 'invalid_outputs';
 if(opts.datasets!==undefined)return rrNamedInputsError(opts.datasets);
 return null;
}
export async function researchCall(b,name,a,ctx,sitePython){
 if(!researchTools.some(t=>t.name===name))return {code:'unknown_tool'};
 if(name==='runner_submit'&&a?.language!==undefined&&!['numeric','l1-script'].includes(a.language))return {code:'invalid_input'};
 if(!b)return {code:'storage_unavailable'};
 try{
  if(!a||typeof a!=='object'||Array.isArray(a))return {code:'invalid_input'};
  if(['runner_workspace_put','runner_workspace_list','runner_workspace_read'].includes(name))return await rrWorkspace(b,name,a);
  if(l1TransferTools.some(tool=>tool.name===name))return await l1TransferCall(b,name,a);
  if(name==='runner_request_receipt'){
   if(Object.keys(a).some(k=>!['request_id','expected_fingerprint'].includes(k))||
      typeof a.request_id!=='string'||!rrreq.test(a.request_id)||
      (a.expected_fingerprint!==undefined&&(typeof a.expected_fingerprint!=='string'||!rrFileHash.test(a.expected_fingerprint))))
    return {code:'invalid_input'};
   const {state}=await rrRead(b);
   const known=state.requests.find(x=>x.request_id===a.request_id);
   if(!known)return {code:'receipt_not_found',safe_to_retry:false};
   if(a.expected_fingerprint!==undefined&&a.expected_fingerprint!==known.fingerprint)
    return {code:'receipt_fingerprint_mismatch',safe_to_retry:false};
   const j=rrFind(state,known.id)??await rrReadArchived(b,known);
   if(j&&(j.request_id!==known.request_id||j.fingerprint!==known.fingerprint))
    return {code:'receipt_inconsistent',safe_to_retry:false};
   return {site:'L1',request_id:known.request_id,request_fingerprint:known.fingerprint,job_id:known.id,
    submitted_at:known.submitted_at,state:j?rrState(j):'result_not_retained',dispatch:'not_requested',
    ...rrPinnedHold(j),
    ...(j?.attempt_id?{attempt_id:j.attempt_id}:{}),...(j?.stop_observed===true?{stop_observed:true}:{})};
  }
  if(name==='runner_recovery_probe')return await rrRecoveryProbe(b,a,sitePython);
  if(name==='runner_capabilities'){
   if(Object.keys(a).length)return {code:'invalid_input'};
   const spec=typeof l1LoadWasiArchiveSpec==='function'?await l1LoadWasiArchiveSpec():undefined;
   return {...l1RunnerCapabilities(spec),runtime_build:rrBuild(),
    optional_verified_dependencies:{"schema":"lx.verified_dependency_fixtures/v1","tested_runtime_build":"7ee6bae93b78e5ec4d94c942667564f0a4999235dc835d7adcc55ca6de77be84","scope":"historical hosted fixed fixtures only; not bundled, not automatically installed","storage_presence":"not_checked","guide":"https://github.com/Unjuno/Lx/blob/6ccff0e6cf789a3b41eb139d488bd93c3102ccb4/sites/l1/examples/CATALOG-36.md","fixtures":[{"distribution":"lxscience","version":"0.1.0","mount_field":"inputs.dependency_ids","digests":["6bbc83e03fa9e85ba889162a5255a5742553e31e9cac9c8ef7c793976a9660f9"]},{"distribution":"emcee","version":"3.1.6","mount_field":"inputs.dependency_ids","digests":["319b8b3b75f1500e6fe32fa145472f66889d87abbec468ccb6d71a44d588b744"]},{"distribution":"scikit-fem","version":"11.0.0","mount_field":"inputs.directory_dependency_id","digests":["e8ec14e6a05b0831308b20525ef344a640f0e10fcf66a39f6b8766d7a9006a00"]},{"distribution":"multipledispatch","version":"1.0.0","mount_field":"inputs.dependency_ids","digests":["c9bc6311e306b689147e811529d8d2df550df5ebd4acd515e07ee2c680eb9d63"]},{"distribution":"munkres","version":"1.1.4","mount_field":"inputs.dependency_ids","digests":["f7353079fc65cf6b2a05307da94657bbf2bb90488fcceeb0e4e66a2523bbf696"]},{"distribution":"ase","version":"3.25.0","mount_field":"inputs.directory_dependency_id","digests":["075c7081831df5d277256baaf96b4238c9b95c5aa845d38b5ca53a908d35b216"]},{"distribution":"patsy","version":"1.0.3","mount_field":"inputs.dependency_ids","digests":["b9e8efdd04c8f4bd9e8a9dcfb72a2f6ebfce70632618d56d478f137e56f3f19b","733325b4e7b2a30dea92861d448ec4fb58ab497b7dd018ae8d61a1fd7a3fc48e"]},{"distribution":"affine","version":"3.0.1","mount_field":"inputs.dependency_ids","digests":["1b01dad89b5bf867d7870a0c4834856c153610b39d40cddd7d82022fe4009026"]}]}};
  }
  if(name==='runner_dataset_multipart_probe')return Object.keys(a).length===1?await l1MultipartProbe(b,a):{code:'invalid_input'};
  if(name==='runner_dataset_put'){
   if(Object.keys(a).some(k=>!['base64','expected_sha256'].includes(k))||a.expected_sha256!==undefined&&!rrFileHash.test(a.expected_sha256))return {code:'invalid_input'};
   if(typeof a.base64!=='string'||a.base64.length<4||a.base64.length%4||a.base64.length>4*Math.ceil(rrDatasetPutMax/3)||!/^[A-Za-z0-9+/]+={0,2}$/.test(a.base64))return {code:'invalid_base64'};
   let raw;try{raw=atob(a.base64);}catch{return {code:'invalid_base64'};}
   if(raw.length>rrDatasetPutMax)return {code:'dataset_too_large'};
   const bytes=Uint8Array.from(raw,c=>c.charCodeAt(0)),dataset_id=await rrDatasetHash(bytes);
   if(a.expected_sha256!==undefined&&a.expected_sha256!==dataset_id)return {code:'dataset_hash_mismatch'};
   const stored=await b.put(rrDatasetKey(dataset_id),bytes,{onlyIf:new Headers({'If-None-Match':'*'})});
   return {dataset_id,bytes:bytes.length,status:stored?'created':'already_present'};
  }
  let workspaceFiles,versions,dataset,project;
  if(name==='runner_project_run'){
   if(Object.keys(a).some(k=>!['request_id','project_id','dependency_id','entry_module','argv','inputs','dataset'].includes(k))||
      typeof a.project_id!=='string'||!rrFileHash.test(a.project_id)||
      a.dependency_id!==undefined&&(typeof a.dependency_id!=='string'||!rrFileHash.test(a.dependency_id))||
      typeof a.entry_module!=='string'||a.entry_module.length>100||!l1ProjectEntry.test(a.entry_module)||
      a.argv!==undefined&&(!Array.isArray(a.argv)||a.argv.length>12||a.argv.some(v=>typeof v!=='string'||rrBytes(v)>256||v.includes('\u0000'))))return {code:'invalid_project_input'};
   const opts=a.inputs===undefined?{}:a.inputs;
   const invalid=rrWasiOptionsError(opts);if(invalid)return {code:invalid};
   if(a.dependency_id&&(opts.dependency_ids?.length||opts.directory_dependency_id))return {code:'invalid_dependency_ids'};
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
   project={project_id:a.project_id,...(a.dependency_id?{dependency_id:a.dependency_id}:{}),entry_module:a.entry_module,argv:a.argv??[]};
   a={request_id:a.request_id,code:l1ProjectProgram(project),inputs:opts,language:'site-wasi-python'};
   name='runner_submit';
  }
  if(name==='runner_dataset_run'){
   if(Object.keys(a).some(k=>!['request_id','code','dataset_id','offset','length','inputs'].includes(k))||typeof a.dataset_id!=='string'||!rrFileHash.test(a.dataset_id))return {code:'invalid_input'};
   const opts=a.inputs===undefined?{}:a.inputs;
   const invalid=rrWasiOptionsError(opts);if(invalid)return {code:invalid};
   if(!Number.isSafeInteger(a.offset)||a.offset<0||!Number.isSafeInteger(a.length)||a.length<1||a.length>rrDatasetRangeMax)return {code:'invalid_dataset_range'};
   const size=await l1DatasetSize(b,a.dataset_id);
   if(size===null)return {code:'dataset_not_found'};
   if(a.offset>size-a.length)return {code:'invalid_dataset_range'};
   dataset={id:a.dataset_id,offset:a.offset,length:a.length};
   a={request_id:a.request_id,code:a.code,inputs:opts,language:'site-wasi-python'};
   name='runner_submit';
  }
  if(name==='runner_workspace_run'){
   const snap=await rrSnapshot(b,a);
   if(!snap.files)return snap;
   workspaceFiles=snap.files;versions=snap.versions;
   a={request_id:a.request_id,code:snap.code,inputs:{},language:'site-wasi-python'};
   name='runner_submit';
  }
  if(name==='runner_submit_site_wasi'){
   if(Object.keys(a).some(k=>!['code','request_id','inputs'].includes(k)))return {code:'invalid_input'};
   const opts=a.inputs??{};
   if(!opts||typeof opts!=='object'||Array.isArray(opts))return {code:'invalid_input'};
   if(opts.profile==='numpy'){
    if(Object.keys(opts).some(k=>!['profile','data'].includes(k))||opts.data!==undefined&&(!opts.data||typeof opts.data!=='object'||Array.isArray(opts.data)||Object.keys(opts.data).length>16))return {code:'invalid_input'};
    a={...a,inputs:opts.data??{},language:'site-numpy-profile'};
   }else{
    const invalid=rrWasiOptionsError(opts);if(invalid)return {code:invalid};
    a={...a,language:'site-wasi-python'};
   }
   name='runner_submit';
  }
  if(name==='runner_submit_site_python'){
   if(Object.keys(a).some(k=>!['code','request_id','inputs'].includes(k)))return {code:'invalid_input'};
   a={...a,language:'site-python'};name='runner_submit';
  }
  if(name==='runner_submit'){
   if(typeof a.request_id!=='string'||!rrreq.test(a.request_id)||typeof a.code!=='string'||!a.code.trim()||
      (['site-wasi-python','site-numpy-profile'].includes(a.language)?(a.code.includes('\u0000')||new TextEncoder().encode(a.code).length>rrWasiBytes):a.code.length>1024)||a.language!==undefined&&!['numeric','l1-script','site-python','site-wasi-python','site-numpy-profile'].includes(a.language)||Object.keys(a).some(k=>!['code','request_id','inputs','language'].includes(k))||
      a.inputs!==undefined&&(!a.inputs||typeof a.inputs!=='object'||Array.isArray(a.inputs)||Object.keys(a.inputs).length>16))return {code:'invalid_input'};
   if(a.language==='site-wasi-python'){
    const invalid=rrWasiOptionsError(a.inputs??{});if(invalid)return {code:invalid};
    if(a.inputs?.datasets!==undefined&&(dataset||workspaceFiles))return {code:'invalid_named_inputs'};
   }
   const payload=JSON.stringify({code:a.code,inputs:a.inputs??{},...(a.language&&a.language!=='numeric'?{language:a.language}:{}),...(workspaceFiles?{workspaceFiles}:{}),...(dataset?{dataset}:{}),...(project?{project}:{})});
   if(new TextEncoder().encode(payload).length>(['site-wasi-python','site-numpy-profile'].includes(a.language)?100*1024:6144))return {code:'input_too_large'};
   const fingerprint=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(payload))),x=>x.toString(16).padStart(2,'0')).join('');
   for(let attempt=0;attempt<3;attempt++){
    const {state,etag}=await rrRead(b);
    const prior=[state.active,...state.past.filter(x=>Date.now()-x.finished_at<rrretention)].find(j=>j?.request_id===a.request_id);
    if(prior)return prior.fingerprint!==fingerprint?{code:'idempotency_conflict'}:{...rrInfo(prior),dispatch:rrDispatch(ctx,b,prior,sitePython)};
    const known=state.requests.find(x=>x.request_id===a.request_id);
    if(known){if(known.fingerprint!==fingerprint)return {code:'idempotency_conflict'};const archived=await rrReadArchived(b,known);return archived?{...rrInfo(archived),dispatch:'not_needed'}:rrLostReceipt(known);}
    if(state.active)return {code:'busy',active_job_id:state.active.id,active_state:rrState(state.active)};
    if(state.requests.length>=rrRequestHistoryMax)return {code:'request_history_full',automatically_replayed:false};
    if(a.language==='site-wasi-python'&&a.inputs?.dependency_ids?.length){
     for(const id of a.inputs.dependency_ids){
      const d=await b.head(rrDatasetKey(id));
      if(!d||!Number.isSafeInteger(d.size)||d.size<1||d.size>256*1024)
       return {code:'dependency_bundle_unavailable',dependency_id:id};
     }
    }
    if(a.language==='site-wasi-python'&&a.inputs?.directory_dependency_id){
     const d=await b.head(rrDatasetKey(a.inputs.directory_dependency_id));
     if(!d||!Number.isSafeInteger(d.size)||d.size<13||d.size>l1DirectoryLimit)return {code:'directory_bundle_unavailable'};
    }
    if(a.language==='site-wasi-python'&&a.inputs?.datasets!==undefined){
     for(const f of a.inputs.datasets){
      const size=await l1DatasetSize(b,f.dataset_id);
      if(!Number.isSafeInteger(size)||size<1)return {code:'dataset_not_found',input_name:f.name};
      if(f.offset>size-f.length)return {code:'invalid_dataset_range',input_name:f.name};
     }
    }
    const execution_manifest=await rrExecManifest(a,versions,dataset,fingerprint,project);
    const j={id:rrNew(),...(execution_manifest?{execution_manifest}:{}),request_id:a.request_id,fingerprint,payload,state:'queued',submitted_at:Date.now(),...(versions?{file_versions:versions}:{}),...(rrIsSitePy(a.language)?{language:a.language}:{})};
    if(await rrWrite(b,{...state,active:j,requests:[...state.requests,rrRequestMeta(j)]},etag))return {...rrInfo(j),dispatch:rrDispatch(ctx,b,j,sitePython)};
   }
   return {code:'checkpoint_changed'};
  }
  if(typeof a.job_id!=='string'||!rrid.test(a.job_id))return {code:'invalid_job_id'};
  if(name==='runner_binary_read'||name==='runner_output_read'){
   const named=name==='runner_output_read';
   if(named&&(typeof a.name!=='string'||!/^[a-z0-9][a-z0-9_-]{0,31}$/.test(a.name)))return {code:'invalid_artifact_range'};
   if(Object.keys(a).some(k=>!(named?['job_id','name','offset','length']:['job_id','offset','length']).includes(k))||!Number.isSafeInteger(a.offset)||a.offset<0||!Number.isSafeInteger(a.length)||a.length<1||a.length>8192)return {code:'invalid_artifact_range'};
  }else if(Object.keys(a).some(k=>k!=='job_id'))return {code:'invalid_input'};
  if(name==='runner_continue')return await rrRun(b,a.job_id,sitePython);
  const {state}=await rrRead(b),retained=state.requests.find(x=>x.id===a.job_id);
  const j=rrFind(state,a.job_id)??await rrReadArchived(b,retained);
  if(name==='runner_artifact_read')return await rrReadArtifact(b,j);
  if(name==='runner_binary_read'||name==='runner_output_read')return await rrReadBinary(b,j,a.offset,a.length,name==='runner_output_read'?a.name:undefined);
  return j?rrInfo(j,name==='runner_result'):retained?rrLostReceipt(retained):{code:'unknown_job'};
 }catch{return {code:'storage_or_runtime_error'};}
}

export {l1TransferRawPut} from './transfer-session.mjs';
