import {runNumeric} from './numeric.mjs';
import {runL1Script} from './l1-script.mjs';
import {l1MultipartProbe} from './multipart-probe.mjs';
import {l1RunnerCapabilities,l1FailureDiagnostic} from './runner-diagnostics.mjs';
import {l1TransferCall,l1TransferTools} from './transfer-session.mjs';
import {l1ProjectEntry,l1ProjectProgram,l1LoadBundle} from './project-bundle.mjs';
const rrkey='research-runner/v1/state.json', rrlease=15000, rrPythonLease=120000, rrretention=24*60*60*1000;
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
 rrTool('runner_submit','Queue a short numerical program on the owner-only L1 Site. One active job. Choose language: numeric for existing expressions, l1-script for bounded scripts, or python for separately isolated CPython. Python waits for an authorized external runner, not a Sites execution. No host shell or network. Use a unique request_id for each program. Returns job_id and dispatch.',rrSchema({request_id:{type:'string',pattern:'^[a-zA-Z0-9_-]{1,80}$'},code:rrCode,inputs:rrinputs,language:{type:'string',enum:['numeric','l1-script','python']}},['request_id','code']),false),
 rrTool('runner_submit_site_python','Queue numerical Python INSIDE this L1 Site. Supports loops, functions, print, and a limited NumPy interface for bounded vectors. No file access, network, shell or arbitrary imports. Read runner_result with returned job_id.',rrSchema({request_id:{type:'string',pattern:'^[a-zA-Z0-9_-]{1,80}$'},code:rrCode,inputs:rrinputs},['request_id','code']),false),
 rrTool('runner_submit_site_wasi','Queue up to 16 KiB of UTF-8 CPython source INSIDE L1 using WASI. Supports Python forms such as classes and comprehensions and a bundled portable standard library plus NumPy 2.5.4, mpmath 1.3.0, svgwrite 1.4.3, SymPy 1.14.0 and a SciPy 1.18.1 subset for linear algebra, special functions, integration, initial-value ODEs and small-scale optimization (see runner_capabilities). No shell, network, runtime package installation or access to Site storage. Optional inputs.fuel lowers the WASI budget. Set inputs.artifact to png to opt in to one PNG up to 64 KiB; emit it with os.write(int(os.environ["L1_ARTIFACT_FD"]), png_bytes). For bounded in-Site NumPy matrix operations, use inputs.profile="numpy" with optional inputs.data for plain numeric inputs; it uses a separate engine and supports only the numerical profile. Read runner_result with returned job_id.',rrSchema({request_id:{type:'string',pattern:'^[a-zA-Z0-9_-]{1,80}$'},code:rrWasiCode,inputs:rrinputs},['request_id','code']),false),
 rrTool('runner_workspace_put','Save a private UTF-8 experiment file in L1. To replace an existing file, pass its current expected_sha256. Maximum 8 KiB per file. Files are readable by WASI only when a workspace run explicitly selects them.',rrSchema({name:rrFileField,content:{type:'string',maxLength:8192},expected_sha256:rrHashField},['name','content']),false),
 rrTool('runner_workspace_list','List private L1 experiment filenames, sizes and version hashes without reading contents.',rrSchema({},[]),true),
 rrTool('runner_workspace_read','Read the current UTF-8 text and SHA-256 of one private L1 experiment file.',rrSchema({name:rrFileField},['name']),true),
 rrTool('runner_workspace_run','Queue a .py workspace file and up to five additional files by exact SHA-256. Python reads only this snapshot under /work. runner_result returns traceback and exit code if it fails. To retry after a fix, submit the new hash with a new request_id.',rrSchema({request_id:{type:'string',pattern:rrreq.source},entry:rrSchema({name:rrFileField,sha256:rrHashField},['name','sha256']),files:{type:'array',maxItems:5,items:rrSchema({name:rrFileField,sha256:rrHashField},['name','sha256'])}},['request_id','entry']),false),
 rrTool('runner_dataset_multipart_probe','Fixed owner-only diagnostic: save one synthetic part, then resume and check the final checksum. No user or external data. Actions start, status, finish.',rrSchema({action:{type:'string',enum:['start','status','finish']}},['action']),false),
 rrTool('runner_dataset_put','Save up to 256 KiB of base64-encoded binary input privately in L1. Returns immutable dataset_id (SHA-256) and bytes.',rrSchema({base64:{type:'string',minLength:4,maxLength:349528},expected_sha256:rrHashField},['base64']),false),
 rrTool('runner_dataset_run','Queue Python in L1 with an explicit byte range of a saved dataset. The selected range is read-only at /work/dataset.bin. Offset is zero-based, length is 1–262144 bytes. No other dataset bytes are loaded.',rrSchema({request_id:{type:'string',pattern:rrreq.source},code:rrWasiCode,dataset_id:rrHashField,offset:{type:'integer',minimum:0},length:{type:'integer',minimum:1,maximum:rrDatasetRangeMax}},['request_id','code','dataset_id','offset','length']),false),
 rrTool('runner_recovery_probe','Owner-only fixed diagnostic on a separate job ledger. No user programs or production job slots. Steps prepare, recover, or before_launch.',rrSchema({step:{type:'string',enum:['prepare','recover','before_launch']}},['step']),false),
 rrTool('runner_project_run','Run a Python module from an immutable project ZIP, optionally with a separately uploaded pure-Python dependency ZIP. Each ZIP at most 256 KiB. No native extensions or package installation. Supply a new request_id.',rrSchema({request_id:{type:'string',pattern:rrreq.source},project_id:rrHashField,dependency_id:rrHashField,entry_module:{type:'string',maxLength:100},argv:{type:'array',maxItems:12,items:{type:'string',maxLength:256}}},['request_id','project_id','entry_module']),false),
 rrTool('runner_capabilities','Read L1 runtime, bundled library versions, implementation limits, and known unsupported features without launching a job.',rrSchema({},[]),true),
 rrTool('runner_status','Read job state without starting or finishing work. Poll at most a few times; if job stays queued, use runner_continue with the same ID.',rrSelect,true),
 rrTool('runner_result','Read completed result, timing and optional artifact metadata without starting work.',rrSelect,true),
 rrTool('runner_artifact_read','Read a completed job’s opted-in image/png as a binary MCP resource. Owner only; never starts a job.',rrSelect,true),
 rrTool('runner_continue','Complete a queued short numerical job if dispatch did not finish, using the same ID. This does not create another job.',rrSelect,false),
 rrTool('runner_next_python','Authorized worker only: look up the ID of the currently queued Python job with no mutation.',rrSchema({},[]),true),
 rrTool('runner_claim_python','Authorized isolated worker only: claim a queued Python job by ID. Do not evaluate in the Site or an unrestricted shell. Returns the program and a short-lived result lease.',rrSelect,false),
 rrTool('runner_finish_python','Authorized isolated worker only: record bounded output after actually running the claimed program in CPython. A matching execution lease is required.',rrSchema({job_id:rrJobId,lease:rrJobId,exit_code:{type:'integer',minimum:0,maximum:255},stdout:{type:'string',maxLength:4000},stderr:{type:'string',maxLength:2000}},['job_id','lease','exit_code','stdout','stderr']),false)
];
const rrNew=()=>crypto.randomUUID().replaceAll('-','');
const rrRequestHistoryMax=2048;
const rrRecovery=j=>j?.state==='running'&&j.lease_until<=Date.now();
const rrState=j=>rrRecovery(j)?'recovery_required':j.state;
const rrRequestMeta=j=>({request_id:j.request_id,id:j.id,fingerprint:j.fingerprint,submitted_at:j.submitted_at});
const rrLostReceipt=j=>({site:'L1',job_id:j.id,state:'result_not_retained',submitted_at:j.submitted_at,dispatch:'not_needed',automatically_replayed:false});
const rrInfo=(j,withResult=false)=>({site:'L1',job_id:j.id,state:rrState(j),submitted_at:j.submitted_at,
 ...(j.attempt_id?{attempt_id:j.attempt_id,start_committed_at:j.start_committed_at}:{}),
 ...(j.stop_observed===true?{stop_observed:true}:{}),
 ...(j.execution_manifest?{execution_manifest:j.execution_manifest}:{}),
 ...(rrRecovery(j)?{recovery_reason:'stop_not_confirmed',slot_held:true,automatically_replayed:false}:{}),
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
  ...(project?{project}:{}),
  ...(dataset?{dataset:{dataset_id:dataset.id,offset_bytes:dataset.offset,length_bytes:dataset.length}}:{}),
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
function rrResume(j){return j.state==='queued';}
function rrDispatch(ctx,b,j,sitePython){
 if(j.language==='python')return j.state==='queued'?'external_python_runner':'not_needed';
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
async function rrPublishTerminal(b,id,attempt){
 for(let n=0;n<3;n++){
  const cur=await rrRead(b), j=rrFind(cur.state,id);
  if(!j)return {code:'unknown_job'};
  if(j!==cur.state.active||j.state!=='running'||j.attempt_id!==attempt)return rrInfo(j);
  const staged=await b.get(rrTerminalKey(id,attempt));
  if(!staged)return rrInfo(j);
  const r=await staged.json();
  if(r.job_id!==id||r.attempt_id!==attempt||r.stop_observed!==true||!['succeeded','failed'].includes(r.outcome?.state))
   return {job_id:id,code:'terminal_receipt_mismatch'};
  const {lease,lease_until,payload,...kept}=j;
  const done={...kept,...r.outcome,finished_at:r.finished_at,stop_observed:true};
  const past=[done,...cur.state.past.filter(x=>Date.now()-x.finished_at<rrretention)].slice(0,24);
  if(await rrWrite(b,{...cur.state,active:null,past},cur.etag))return rrInfo(done);
 }
 return {job_id:id,code:'checkpoint_changed'};
}
async function rrRun(b,id,sitePython){
 const {state,etag}=await rrRead(b);const j=rrFind(state,id);
 if(!j)return {code:'unknown_job'};
 if(j.language==='python')return {job_id:id,code:'external_python_runner_required'};
 if(j===state.active&&j.state==='running'&&j.attempt_id)return rrPublishTerminal(b,id,j.attempt_id);
 if(j!==state.active||!rrResume(j))return rrInfo(j);
 if(j.execution_manifest&&j.execution_manifest.runtime_build!==rrBuild()){
  const {payload,...pinned}=j;
  const stopped={...pinned,state:'failed',error:'pinned_runtime_unavailable',finished_at:Date.now()};
  const past=[stopped,...state.past.filter(x=>Date.now()-x.finished_at<rrretention)].slice(0,24);
  if(!await rrWrite(b,{...state,active:null,past},etag))return {job_id:id,code:'checkpoint_changed'};
  return rrInfo(stopped,true);
 }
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
  if(program.dataset){
   const {id,offset,length}=program.dataset;
   const object=await b.get(rrDatasetKey(id),{range:{offset,length}});
   if(!object)throw Error('dataset_not_found');
   if(object.range&&(object.range.offset!==offset||object.range.length!==length))throw Error('dataset_range_mismatch');
   const bytes=new Uint8Array(length);
   const reader=object.body.getReader();let cursor=0;
   try{
    for(;;){
     const {value,done}=await reader.read();if(done)break;
     if(cursor+value.byteLength>length){await reader.cancel();throw Error('dataset_range_mismatch');}
     bytes.set(value,cursor);cursor+=value.byteLength;
    }
   }finally{reader.releaseLock();}
   if(cursor!==length)throw Error('dataset_range_mismatch');
   program.datasetBytes=bytes;
  }
  if(['site-python','site-wasi-python','site-numpy-profile'].includes(program.language)){
   const ran=sitePython?await sitePython(program):{exit_code:1,stdout:'',stderr:'site_python_unavailable',runtime:'site_worker',language:'site-python'};
   const {artifact_bytes,artifact_error,...result}=ran;
   const opted=program.language==='site-wasi-python'&&program.inputs?.artifact==='png';
   let error=result.exit_code===0?null:(artifact_error||result.termination||result.stderr||'site_python_error');
   if(!error&&opted){
    if(!(artifact_bytes instanceof Uint8Array)||!artifact_bytes.length)error='artifact_missing';
    else {
     const output=await rrStoreArtifact(b,id,claim.attempt_id,artifact_bytes);
     if(output.error)error=output.error;else result.artifact=output.artifact;
    }
   }
   outcome={state:error?'failed':'succeeded',result,...(error?{error}:{})};
  }else outcome={state:'succeeded',result:program.language==='l1-script'?runL1Script(program.code,program.inputs):runNumeric(program)};
 }
 catch(e){const code=String(e?.message??'');outcome={state:'failed',error:/^(dataset_(not_found|range_mismatch)|project_bundle_(unavailable|integrity)|runtime_archive_unavailable|runtime_part_(missing|size_mismatch)|runtime_plot_assets_unavailable)$/.test(code)?code:program.language==='l1-script'&&/^script_[a-z_]+$/.test(code)?code:'unsupported_or_invalid_program',...(program.language==='l1-script'?{result:{exit_code:1}}:{})};}
 const finished=Date.now();
 // Reaching this point means the only synchronous guest call returned or threw.
 // Persist terminal output first; only then publish it and release the slot.
 await b.put(rrTerminalKey(id,claim.attempt_id),JSON.stringify({job_id:id,attempt_id:claim.attempt_id,
  stop_observed:true,finished_at:finished,outcome}),{onlyIf:new Headers({'If-None-Match':'*'})});
 return rrPublishTerminal(b,id,claim.attempt_id);
}
async function rrPython(b,name,a){
 const {state,etag}=await rrRead(b),j=rrFind(state,a.job_id);
 if(!j)return {code:'unknown_job'};
 if(j.language!=='python')return {code:'python_job_required'};
 if(j!==state.active)return rrInfo(j);
 if(name==='runner_claim_python'){
  if(Object.keys(a).some(k=>k!=='job_id'))return {code:'invalid_input'};
  if(!rrResume(j))return rrInfo(j);
  const claim={...j,state:'running',attempt_id:rrNew(),start_committed_at:Date.now(),started_at:Date.now(),lease:rrNew(),lease_until:Date.now()+rrPythonLease};
  if(!await rrWrite(b,{...state,active:claim},etag))return {job_id:j.id,code:'checkpoint_changed'};
  const {code,inputs}=JSON.parse(j.payload);
  return {...rrInfo(claim),lease:claim.lease,lease_until:claim.lease_until,code,inputs};
 }
 if(Object.keys(a).some(k=>!['job_id','lease','exit_code','stdout','stderr'].includes(k))||
    typeof a.stdout!=='string'||a.stdout.length>4000||typeof a.stderr!=='string'||a.stderr.length>2000||
    !Number.isInteger(a.exit_code)||a.exit_code<0||a.exit_code>255)return {code:'invalid_result'};
 if(j.state!=='running'||!rrid.test(a.lease??'')||a.lease!==j.lease)return {code:'invalid_lease'};
 const {lease,lease_until,payload,...kept}=j;
 const done={...kept,state:a.exit_code===0?'succeeded':'failed',finished_at:Date.now(),
  result:{language:'python',stdout:a.stdout,stderr:a.stderr,exit_code:a.exit_code,executor:'external_python',runtime:'cpython'}};
 const past=[done,...state.past.filter(x=>Date.now()-x.finished_at<rrretention)].slice(0,24);
 if(!await rrWrite(b,{...state,active:null,past},etag))return {job_id:j.id,code:'checkpoint_changed'};
 return rrInfo(done);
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
export async function researchCall(b,name,a,ctx,sitePython){
 if(!b)return {code:'storage_unavailable'};
 try{
  if(!a||typeof a!=='object'||Array.isArray(a))return {code:'invalid_input'};
  if(['runner_workspace_put','runner_workspace_list','runner_workspace_read'].includes(name))return await rrWorkspace(b,name,a);
  if(l1TransferTools.some(tool=>tool.name===name))return await l1TransferCall(b,name,a);
  if(name==='runner_recovery_probe')return await rrRecoveryProbe(b,a,sitePython);
  if(name==='runner_capabilities'){
   if(Object.keys(a).length)return {code:'invalid_input'};
   const spec=typeof l1LoadWasiArchiveSpec==='function'?await l1LoadWasiArchiveSpec():undefined;
   return {...l1RunnerCapabilities(spec),runtime_build:rrBuild()};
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
   if(Object.keys(a).some(k=>!['request_id','project_id','dependency_id','entry_module','argv'].includes(k))||
      typeof a.project_id!=='string'||!rrFileHash.test(a.project_id)||
      a.dependency_id!==undefined&&(typeof a.dependency_id!=='string'||!rrFileHash.test(a.dependency_id))||
      typeof a.entry_module!=='string'||a.entry_module.length>100||!l1ProjectEntry.test(a.entry_module)||
      a.argv!==undefined&&(!Array.isArray(a.argv)||a.argv.length>12||a.argv.some(v=>typeof v!=='string'||rrBytes(v)>256||v.includes('\u0000'))))return {code:'invalid_project_input'};
   project={project_id:a.project_id,...(a.dependency_id?{dependency_id:a.dependency_id}:{}),entry_module:a.entry_module,argv:a.argv??[]};
   a={request_id:a.request_id,code:l1ProjectProgram(project),language:'site-wasi-python'};
   name='runner_submit';
  }
  if(name==='runner_dataset_run'){
   if(Object.keys(a).some(k=>!['request_id','code','dataset_id','offset','length'].includes(k))||typeof a.dataset_id!=='string'||!rrFileHash.test(a.dataset_id))return {code:'invalid_input'};
   if(!Number.isSafeInteger(a.offset)||a.offset<0||!Number.isSafeInteger(a.length)||a.length<1||a.length>rrDatasetRangeMax)return {code:'invalid_dataset_range'};
   const object=await b.head(rrDatasetKey(a.dataset_id));
   if(!object)return {code:'dataset_not_found'};
   if(a.offset>object.size-a.length)return {code:'invalid_dataset_range'};
   dataset={id:a.dataset_id,offset:a.offset,length:a.length};
   a={request_id:a.request_id,code:a.code,language:'site-wasi-python'};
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
    if(Object.keys(opts).some(k=>!['fuel','artifact'].includes(k))||opts.artifact!==undefined&&opts.artifact!=='png'||opts.fuel!==undefined&&(!Number.isInteger(opts.fuel)||opts.fuel<1||opts.fuel>650000000))return {code:'invalid_input'};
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
      (['site-wasi-python','site-numpy-profile'].includes(a.language)?(a.code.includes('\u0000')||new TextEncoder().encode(a.code).length>rrWasiBytes):a.code.length>1024)||a.language!==undefined&&!['numeric','l1-script','python','site-python','site-wasi-python','site-numpy-profile'].includes(a.language)||Object.keys(a).some(k=>!['code','request_id','inputs','language'].includes(k))||
      a.inputs!==undefined&&(!a.inputs||typeof a.inputs!=='object'||Array.isArray(a.inputs)||Object.keys(a.inputs).length>16))return {code:'invalid_input'};
   const payload=JSON.stringify({code:a.code,inputs:a.inputs??{},...(a.language&&a.language!=='numeric'?{language:a.language}:{}),...(workspaceFiles?{workspaceFiles}:{}),...(dataset?{dataset}:{}),...(project?{project}:{})});
   if(new TextEncoder().encode(payload).length>(['site-wasi-python','site-numpy-profile'].includes(a.language)?100*1024:6144))return {code:'input_too_large'};
   const fingerprint=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(payload))),x=>x.toString(16).padStart(2,'0')).join('');
   for(let attempt=0;attempt<3;attempt++){
    const {state,etag}=await rrRead(b);
    const prior=[state.active,...state.past.filter(x=>Date.now()-x.finished_at<rrretention)].find(j=>j?.request_id===a.request_id);
    if(prior)return prior.fingerprint!==fingerprint?{code:'idempotency_conflict'}:{...rrInfo(prior),dispatch:rrDispatch(ctx,b,prior,sitePython)};
    const known=state.requests.find(x=>x.request_id===a.request_id);
    if(known)return known.fingerprint===fingerprint?rrLostReceipt(known):{code:'idempotency_conflict'};
    if(state.active)return {code:'busy',active_job_id:state.active.id,active_state:rrState(state.active)};
    if(state.requests.length>=rrRequestHistoryMax)return {code:'request_history_full',automatically_replayed:false};
    const execution_manifest=await rrExecManifest(a,versions,dataset,fingerprint,project);
    const j={id:rrNew(),...(execution_manifest?{execution_manifest}:{}),request_id:a.request_id,fingerprint,payload,state:'queued',submitted_at:Date.now(),...(versions?{file_versions:versions}:{}),...(['python','site-python','site-wasi-python','site-numpy-profile'].includes(a.language)?{language:a.language}:{})};
    if(await rrWrite(b,{...state,active:j,requests:[...state.requests,rrRequestMeta(j)]},etag))return {...rrInfo(j),dispatch:rrDispatch(ctx,b,j,sitePython)};
   }
   return {code:'checkpoint_changed'};
  }
  if(name==='runner_next_python'){if(Object.keys(a).length)return {code:'invalid_input'};const j=(await rrRead(b)).state.active;return j?.language==='python'&&rrResume(j)?rrInfo(j):{state:'idle'};}
  if(typeof a.job_id!=='string'||!rrid.test(a.job_id))return {code:'invalid_job_id'};
  if(name==='runner_claim_python'||name==='runner_finish_python')return await rrPython(b,name,a);
  if(Object.keys(a).some(k=>k!=='job_id'))return {code:'invalid_input'};
  if(name==='runner_continue')return await rrRun(b,a.job_id,sitePython);
  const {state}=await rrRead(b),j=rrFind(state,a.job_id);
  if(name==='runner_artifact_read')return await rrReadArtifact(b,j);
  const retained=state.requests.find(x=>x.id===a.job_id);
  return j?rrInfo(j,name==='runner_result'):retained?rrLostReceipt(retained):{code:'unknown_job'};
 }catch{return {code:'storage_or_runtime_error'};}
}
