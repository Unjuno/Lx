/* Source-only Image Project dispatch candidate. Formal owner binding remains
 * null and the separately pinned Project policy is off. No ambient loaders.
 * The opaque issuers below are internal build composition APIs, not authentication.
 * Do NOT bind them until the protected Site host can attest its real owner and
 * physical stock binding; a private fixture can supply an isolated equivalent.
 */
import {IMAGE26_PROJECT_CONTRACT as C,IMAGE26_MATERIAL_ID as MATERIAL,IMAGE26_PROVIDER_SWITCH as SWITCH,
 image26ClaimIntended,validateExactImage26Claim} from "./image26-project-selector-disabled.mjs";
const NO_PLOT=Object.freeze([12511,"2c6839dbd44b379153595b5be241b10adf5e3be35d0ef0154480eef36ee404df"]);
const ZIP_LOADER=Object.freeze([5679,"549594a8a1d9d4feb58934e2969a3a7f417078b40a4853d25fb7880d55b40538"]);
const TYPED_WIRE=Object.freeze([2975,"c0587e8a16ddf151e77b49b67f9fbf9b6f561c0b4a3c0ffee0a438279ccfce6f"]);
const I43=Object.freeze(["args_get","args_sizes_get","environ_get","environ_sizes_get","clock_res_get","clock_time_get","fd_advise","fd_close","fd_datasync","fd_fdstat_get","fd_fdstat_set_flags","fd_filestat_get","fd_filestat_set_size","fd_filestat_set_times","fd_pread","fd_prestat_get","fd_prestat_dir_name","fd_pwrite","fd_read","fd_readdir","fd_renumber","fd_seek","fd_sync","fd_tell","fd_write","path_create_directory","path_filestat_get","path_filestat_set_times","path_link","path_open","path_readlink","path_remove_directory","path_rename","path_symlink","path_unlink_file","poll_oneoff","proc_exit","sched_yield","random_get","sock_accept","sock_recv","sock_send","sock_shutdown"]);
const MODULE_EXPORTS="__l1_remaining:global,_start:function,memory:memory";
const KEY="research-runner/runtime-archive/v1/"+C.gzip[1];
const SPEC=Object.freeze({compressed_bytes:C.gzip[0],compressed_sha256:C.gzip[1],zip_bytes:C.zip[0],zip_sha256:C.zip[1]});
const OWNER_NAME="local_image26_dispatch_owner";
const PROJECT_MARK="local_image26_project";
const factories=new WeakMap(),resolvers=new WeakMap(),authorities=new WeakMap(),admissions=new WeakMap(),attempts=new WeakMap();
const hex64=x=>typeof x==="string"&&/^[0-9a-f]{64}$/.test(x);
const hex32=x=>typeof x==="string"&&/^[0-9a-f]{32}$/.test(x);
const own=(x,k)=>x!=null&&typeof x==="object"&&Object.hasOwn(x,k);
const pair=(a,b)=>Array.isArray(a)&&a.length===2&&a[0]===b[0]&&a[1]===b[1];
const sameKeys=(x,n)=>x!==null&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).sort().join(",")===n.slice().sort().join(",");
const opaque=()=>Object.freeze(Object.create(null));
export const IMAGE26_DISPATCH_READY_SOURCE_CONTRACT=Object.freeze({no_plot_source:NO_PLOT,stock_pinned_zip_source:ZIP_LOADER,
 compressed_key:KEY,compressed_archive_spec:SPEC,typed_preview1_names_only:I43,
 independent_typed_preview1_reference:TYPED_WIRE,known_runtime_denial:76,
 original_owner_must_be_verified_by_protected_host:true,factory_import_at_disabled_startup:false,
 artifact_attestation_is_external:true,production_enabled:false});
/* Private build assembler or the future admitted static-import module calls
 * this with audited source/asset identities. The projection validates import
 * names and export kinds, not compiled bytes or function signatures; the
 * loader provenance and typed Wasm receipt must prove those separately. */
export function bindImage26ExactFactory({compiled,createNoPlot,loadPinnedZip,materials}){
 if(!sameKeys(materials,["wasm","zip","gzip","no_plot_source","stock_zip_source","typed_preview1","material_id"])||
    materials.material_id!==MATERIAL||!pair(materials.wasm,C.wasm)||!pair(materials.zip,C.zip)||!pair(materials.gzip,C.gzip)||
    !pair(materials.no_plot_source,NO_PLOT)||!pair(materials.stock_zip_source,ZIP_LOADER)||
    !pair(materials.typed_preview1,TYPED_WIRE)||
    typeof createNoPlot!=="function"||typeof loadPinnedZip!=="function"||!(compiled instanceof WebAssembly.Module))
  throw Error("image26_factory_inputs_mismatch");
 const im=WebAssembly.Module.imports(compiled);
 if(im.length!==43||im.some((x,i)=>x.module!=="wasi_snapshot_preview1"||x.kind!=="function"||x.name!==I43[i])||
    WebAssembly.Module.exports(compiled).map(x=>x.name+":"+x.kind).sort().join(",")!==MODULE_EXPORTS)
  throw Error("image26_factory_module_shape_mismatch");
 const t=opaque();factories.set(t,Object.freeze({compiled,createNoPlot,loadPinnedZip}));return t;
}
/* This is an in-process protected-host composition point, never a tool input.
 * verifyExistingOwner must be authoritative for this request and Site binding.
 * Do not substitute a header, env boolean, declared user, or public request
 * field. An unbound formal build installs NO request binder. */
export function buildImage26ProtectedRequestBinder({factory,verifyExistingOwner,build_scope}){
 if(!factories.has(factory)||typeof verifyExistingOwner!=="function"||
    !sameKeys(build_scope,["owner_scope_sha256","binding_scope_sha256","runtime_build"])||
    !Object.values(build_scope).every(hex64))throw Error("image26_protected_hook_unbound");
 const binding=Object.freeze({...build_scope});
 return (request,env,ctx)=>{
  const bucket=env?.PROBE_LOG;
  const resolver=opaque();
  resolvers.set(resolver,{bucket,binding,factory,checked:null,verify:()=>verifyExistingOwner(request,env,ctx)});
  return resolver;
 };
}
export const image26ProjectRequestIsExplicit=a=>a?.inputs?.profile===C.id;
export function image26DispatchIntended(record,known){
 return image26ClaimIntended(record,known)||own(record,OWNER_NAME)||own(known,OWNER_NAME);
}
export async function resolveImage26ProtectedAuthority(token,bucket,runtimeBuild){
 const r=resolvers.get(token);
 if(!SWITCH.owner_enabled||!r||!bucket||r.bucket!==bucket||r.binding.runtime_build!==runtimeBuild)return null;
 r.checked??=(async()=>{
  try{
   const p=await r.verify();
   if(!sameKeys(p,["owner_verified","owner_scope_sha256","binding_scope_sha256","runtime_build"])||p.owner_verified!==true||
      Object.entries(r.binding).some(([k,v])=>p[k]!==v))return null;
   const t=opaque();authorities.set(t,Object.freeze({factory:r.factory,binding:r.binding,bucket}));return t;
  }catch{return null;}
 })();
 return r.checked;
}
function mark(auth,fp){
 if(!auth||!hex64(fp))return null;
 return Object.freeze({schema:"lx.private.image26.owner-dispatch-admission/v1",material_identity_sha256:MATERIAL,
  owner_scope_sha256:auth.binding.owner_scope_sha256,binding_scope_sha256:auth.binding.binding_scope_sha256,
  runtime_build:auth.binding.runtime_build,request_fingerprint:fp});
}
function projectMark(fp){
 return hex64(fp)?Object.freeze({material_identity_sha256:MATERIAL,contract_sha256:C.detached_contract[1],request_fingerprint:fp}):null;
}
function exactMark(seen,expected){
 return expected!==null&&sameKeys(seen,Object.keys(expected))&&Object.entries(expected).every(([k,v])=>seen[k]===v);
}
export function image26AcceptedOwnerFields(authority,fp){
 const m=mark(authorities.get(authority),fp);
 if(!SWITCH.owner_enabled||!SWITCH.submit_enabled||!m)throw Error("image26_owner_not_verified");
 return {[OWNER_NAME]:m};
}
export function image26RetainOwnerFields(record){
 return own(record,OWNER_NAME)?{[OWNER_NAME]:record[OWNER_NAME]}:{};
}
export function holdImage26StockDispatch(lineage=false){
 return {code:"pinned_runtime_unavailable",slot_held:true,safe_to_retry:false,
  automatically_replayed:false,candidate_lineage_verified:lineage===true,dispatch_enabled:false};
}
export async function admitImage26StockDispatch(authority,record,known){
 const auth=authorities.get(authority);
 const expected=mark(auth,record?.fingerprint),projection=projectMark(record?.fingerprint);
 if(!SWITCH.owner_enabled||!SWITCH.dispatch_enabled||!auth||!factories.has(auth.factory)||
    !exactMark(record?.[OWNER_NAME],expected)||!exactMark(known?.[OWNER_NAME],expected)||
    !exactMark(record?.[PROJECT_MARK],projection)||!exactMark(known?.[PROJECT_MARK],projection)||
    record?.execution_manifest?.runtime_build!==auth.binding.runtime_build)return null;
 let v;try{v=await validateExactImage26Claim(record,known);}catch{return null;}
 if(!v)return null;
 const handle=opaque();admissions.set(handle,Object.freeze({auth,expected,projection,record_id:record.id,request_id:record.request_id,
  stock_payload:record.payload,stock_manifest:JSON.stringify(record.execution_manifest),
  source_sha256:record.execution_manifest.source_sha256,admitted_state:record.state}));return handle;
}
export function bindImage26CasWinner(handle,claim){
 const a=admissions.get(handle);
 if(!a||a.admitted_state!=="queued"||claim?.state!=="running"||claim.id!==a.record_id||claim.request_id!==a.request_id||
    claim.payload!==a.stock_payload||claim.fingerprint!==a.expected.request_fingerprint||
    !hex32(claim.attempt_id)||!hex32(claim.lease)||!Number.isSafeInteger(claim.start_committed_at)||
    !Number.isSafeInteger(claim.lease_until)||claim.lease_until<=claim.start_committed_at||
    JSON.stringify(claim.execution_manifest)!==a.stock_manifest||!exactMark(claim[OWNER_NAME],a.expected)||
    !exactMark(claim[PROJECT_MARK],a.projection))return null;
 const t=opaque();attempts.set(t,{...a,attempt_id:claim.attempt_id,lease:claim.lease,lease_until:claim.lease_until,
  start_committed_at:claim.start_committed_at,consumed:false});admissions.delete(handle);return t;
}
export function image26ExactActiveAttempt(ticket,active,known,now){
 const a=attempts.get(ticket);
 return Boolean(a&&Number.isSafeInteger(now)&&now>=a.start_committed_at&&now<a.lease_until&&
  active?.state==="running"&&active.id===a.record_id&&active.request_id===a.request_id&&
  active.attempt_id===a.attempt_id&&active.lease===a.lease&&active.lease_until===a.lease_until&&
  active.start_committed_at===a.start_committed_at&&active.payload===a.stock_payload&&
  active.fingerprint===a.expected.request_fingerprint&&JSON.stringify(active.execution_manifest)===a.stock_manifest&&
  exactMark(active[OWNER_NAME],a.expected)&&exactMark(active[PROJECT_MARK],a.projection)&&
  known?.id===a.record_id&&known.request_id===a.request_id&&known.fingerprint===a.expected.request_fingerprint&&
  exactMark(known[OWNER_NAME],a.expected)&&exactMark(known[PROJECT_MARK],a.projection));
}
function stockImage26Options(ticket,p){
 const src=JSON.parse(ticket.stock_payload);
 const input=p?.inputs,flags=src.inputs;
 const bytes=(x,n)=>x instanceof Uint8Array&&x.byteLength===n;
 if(p?.language!=="site-wasi-python"||p.code!==src.code||JSON.stringify(p.project)!==JSON.stringify(src.project)||
    JSON.stringify(input)!==JSON.stringify(flags)||input.profile!==C.id||input.fuel!==650000000||
    p.workspaceFiles!==undefined||p.dataset!==undefined||p.datasetBytes!==undefined||
    !Array.isArray(p.projectFiles)||p.projectFiles.length!==1||p.projectFiles[0]?.name!=="project.zip"||
    !bytes(p.projectFiles[0].data,C.project[0])||
    !Array.isArray(p.datasetFiles)||p.datasetFiles.length!==1||p.datasetFiles[0]?.name!=="image"||
    !bytes(p.datasetFiles[0].data,C.mask[0])||
    !Array.isArray(p.dependencyFiles)||p.dependencyFiles.length!==0||
    !Array.isArray(p.directoryFiles)||p.directoryFiles.length!==39||
    p.directoryFiles.some(f=>typeof f?.path!=="string"||!(f.data instanceof Uint8Array))||
    typeof p.dependencyBootstrap!=="string"||p.dependencyBootstrap.length<1||p.dependencyBootstrap.length>4096)
  throw Error("invalid_project_snapshot");
 // Stock already verified the Projects, named range content hash and LXDIR.
 // Only its assembled views enter the exact read-only no-plot host.
 return {fuel:C.fuel,projectFiles:p.projectFiles,datasetFiles:p.datasetFiles,dependencyFiles:p.dependencyFiles,
  directoryFiles:p.directoryFiles,dependencyBootstrap:p.dependencyBootstrap,
  outputs:[{name:C.name,max_bytes:C.max_bytes}]};
}
export async function executeImage26VerifiedAttempt(ticket,program,bucket,verifyCurrent){
 const a=attempts.get(ticket),f=a&&factories.get(a.auth.factory);
 if(!SWITCH.dispatch_enabled||!a||a.consumed||!f||a.auth.bucket!==bucket||typeof verifyCurrent!=="function")
  return {held:true};
 a.consumed=true;
 const options=stockImage26Options(a,program);
 if(!await verifyCurrent())return {held:true};
 // This projection has one exact data key, with the existing stock streaming
 // decompression and both compressed/expanded integrity checks. No list/put.
 const zip=await f.loadPinnedZip(Object.freeze({
  get:key=>{if(key!==KEY)throw Error("runtime_archive_unavailable");return bucket.get(key);}
 }),SPEC);
 if(!(zip instanceof Uint8Array)||zip.byteLength!==C.zip[0])throw Error("runtime_archive_unavailable");
 if(!await verifyCurrent())return {held:true};
 const run=f.createNoPlot(f.compiled,zip);
 if(typeof run!=="function")throw Error("runtime_archive_unavailable");
 return {held:false,result:await run(program.code,options)};
}

/* Combined entry read path: stored Image receipts keep their original build
 * mark. Current protected-owner/binding authorization is separate from the
 * historical stamp; reading never authorizes dispatch. */
export async function image26LiveReceiptMatches(authority,record,known){
 const auth=authorities.get(authority),expected=mark(auth,record?.fingerprint),projection=projectMark(record?.fingerprint);
 if(!SWITCH.owner_enabled||!auth||!exactMark(record?.[OWNER_NAME],expected)||!exactMark(known?.[OWNER_NAME],expected)||
    !exactMark(record?.[PROJECT_MARK],projection)||!exactMark(known?.[PROJECT_MARK],projection)||
    record?.execution_manifest?.runtime_build!==auth.binding.runtime_build)return false;
 try{return Boolean(await validateExactImage26Claim(record,known));}catch{return false;}
}
export function image26SavedReceiptMatches(authority,record,known){
 const auth=authorities.get(authority),m=record?.execution_manifest,p=m?.runtime_profile;
 const original=mark(auth,record?.fingerprint),projection=projectMark(record?.fingerprint);
 if(!SWITCH.owner_enabled||!auth||!original||!projection||!hex64(m?.runtime_build)||!known||
    !hex32(record?.id)||record.id!==known.id||record.request_id!==known.request_id||
    record.fingerprint!==known.fingerprint||record.language!=="site-wasi-python"||
    !["succeeded","failed"].includes(record.state)||record.stop_observed!==true||!hex32(record.attempt_id)||
    !Number.isSafeInteger(record.finished_at)||m.schema!=="l1.execution/v1"||m.runtime!=="site-wasi-python"||
    m.request_fingerprint!==record.fingerprint||m.result_retention!=="archived"||!hex64(m.source_sha256)||
    !Number.isSafeInteger(m.source_bytes)||m.source_bytes<1||m.source_bytes>16384||
    m.python_version!=="3.15.2"||m.abi!=="wasi_snapshot_preview1"||m.limits?.fuel!==C.fuel||
    m.limits?.guest_linear_memory_bytes!==100663296||m.artifact!==undefined||m.dataset!==undefined||
    m.dependency_ids!==undefined||!Array.isArray(m.file_versions)||m.file_versions.length!==0||
    !sameKeys(p,["id","material_identity_sha256","scope","wasm_sha256","stdlib_sha256"])||
    p.id!==C.id||p.material_identity_sha256!==MATERIAL||p.scope!==C.scope||
    p.wasm_sha256!==C.wasm[1]||p.stdlib_sha256!==C.zip[1]||
    !sameKeys(m.project,["project_id","entry_module","argv"])||m.project.project_id!==C.project[1]||
    m.project.entry_module!==C.entry||!Array.isArray(m.project.argv)||m.project.argv.length!==0||
    m.directory_dependency_id!==C.lxdir[1]||!Array.isArray(m.datasets)||m.datasets.length!==1||
    !Array.isArray(m.outputs)||m.outputs.length!==1)return false;
 const d=m.datasets[0],o=m.outputs[0],historical={...original,runtime_build:m.runtime_build};
 return sameKeys(d,["name","dataset_id","offset_bytes","length_bytes","sha256"])&&d.name==="image"&&
  d.dataset_id===C.mask[1]&&d.sha256===C.mask[1]&&d.offset_bytes===0&&d.length_bytes===C.mask[0]&&
  sameKeys(o,["name","max_bytes","mime_type"])&&o.name===C.name&&o.max_bytes===C.max_bytes&&o.mime_type==="application/octet-stream"&&
  exactMark(record[OWNER_NAME],historical)&&exactMark(known[OWNER_NAME],historical)&&
  exactMark(record[PROJECT_MARK],projection)&&exactMark(known[PROJECT_MARK],projection);
}
export function image26TerminalTag(j){
 if(!own(j,OWNER_NAME)||!own(j,PROJECT_MARK))return {};
 return {[OWNER_NAME]:j[OWNER_NAME],[PROJECT_MARK]:j[PROJECT_MARK]};
}
export function image26TerminalMatches(j,t){
 const ownMark=j?.[OWNER_NAME],project=j?.[PROJECT_MARK];
 return Boolean(ownMark&&typeof ownMark==="object"&&project&&typeof project==="object"&&
  exactMark(t?.[OWNER_NAME],ownMark)&&exactMark(t?.[PROJECT_MARK],project));
}
