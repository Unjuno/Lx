/* Canonical existing GPT Sites entry composer, build time only.
 * No runtime imports of this file, no Linux-native execution mode and no
 * provider or result operations. Supplied physical assets are a separate gate.
 * The pre-stamp entry is generated from the original checked source once.
 */
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
const SOURCE_PINS={
 "numeric.mjs": [
  4417,
  "b74e7f5bfa3fdf970a8e330c9fd7ceae4755cc35613775d31b1c0034eb51de14"
 ],
 "l1-script.mjs": [
  5499,
  "31843c34f821de7850ec004477104b9567bb76865db467ce7861e57d69dbcabf"
 ],
 "multipart-probe.mjs": [
  2407,
  "60aa804666a8ed09819b030fd27dcd2e50deeba2beaa8ea2aaa1132d278ef542"
 ],
 "runner-diagnostics.mjs": [
  10238,
  "d01b0a3a54c93ad5e2e22a0d28792596bbccd2081bb80b2753ae7ed999a09f6f"
 ],
 "transfer-session.mjs": [
  19357,
  "e4f44b76a3707cceb706f36bc5028dcaa9cfdd4e2762a13aeee18a2956c82a32"
 ],
 "project-bundle.mjs": [
  5907,
  "8d57663b187c8299af2c88258e383137482b575c60cf6a96870d35bc293e2c13"
 ],
 "ops-dashboard.mjs": [
  2209,
  "53e661450e772e248a624cd42e8626e41cc75052b625976c71d166a6289af264"
 ],
 "scripts/pack-ops-dashboard.mjs": [
  585,
  "322ea27ced81d432373b6f010b8f73b4560f6455b5bedf48879ae307855e18ad"
 ],
 "ops-dashboard.html": [
  6896,
  "166663237682ec6684e32342f66bf513dd07c9b9786333540bf1fc4d22a00c3a"
 ],
 "research-runner.mjs": [
  50624,
  "570943835c17cf577b6be6a818dca82b9f8255cdc027fec1128763004d96d66c"
 ],
 "worker.mjs": [
  15005,
  "0e6a94d5d35a2ca5270a8d61a3216221ac8685d8565e87481260e7c60ddf06a5"
 ],
 "scripts/build-worker.sh": [
  1058,
  "993405bdee96279cc63f942cee00a2276a730edeb21aae9985ebd1fc7e4b0c20"
 ],
 "scripts/build.sh": [
  451,
  "600f428961ccd764f3c217ffd3f96290328d717a65d25d902bcd4196ebb7f04c"
 ],
 "scripts/stamp-runtime.mjs": [
  952,
  "b3f06215246de5f7185f38e188c3d8a595b7b7f9d0825c03fa2514004607c1ea"
 ]
};
/* The canonical legacy rewrite source is provenance only and is omitted
 * from repository transport. Its three necessary source seams are already
 * exact below. It is not an asset acquisition input. */
export const legacyRewriteProvenance=Object.freeze([4823,"e8a796983819bef92234933d1dee2386130dff53341710917f322fec864a9591"]);
const SPANS={
 "r5": [
  [
   62,
   "",
   "  if(rrCodecIntent(j,undefined,p)&&\n     (!l1AddedProfilesEnabled||!rrCodecBindingMatches(j)||p.language!=='site-wasi-python'||p.inputs?.profile!==j.execution_manifest?.runtime_profile?.id))\n   return rrHold('pinned_runtime_unavailable');\n"
  ],
  [
   67,
   "const rrRequestMeta=j=>({request_id:j.request_id,id:j.id,fingerprint:j.fingerprint,submitted_at:j.submitted_at});\n",
   "const rrCodecTag=j=>j.local_codec_material===undefined?{}:{local_codec_material:j.local_codec_material};\nconst rrRequestMeta=(j,carryProfile=true)=>({request_id:j.request_id,id:j.id,fingerprint:j.fingerprint,submitted_at:j.submitted_at,\n ...(carryProfile?rrCodecTag(j):{})});\nfunction rrCodecIntent(j,known,p){\n return known?.local_codec_material!==undefined||j?.local_codec_material!==undefined||\n   j?.execution_manifest?.runtime_profile!==undefined||\n   p?.language==='site-wasi-python'&&p.inputs?.profile!==undefined;\n}\nfunction rrCodecBindingMatches(j){\n const m=j.execution_manifest, r=m?.runtime_profile, profile=l1AddedProfile(r?.id);\n if(r?.id===l1CP313OptionalProfile.id&&!l1ExactCP313Manifest(m))return false;\n return !!profile&&j.language==='site-wasi-python'&&j.local_codec_material===profile.material_identity_sha256&&\n  m?.schema==='l1.execution/v1'&&m.runtime===j.language&&m.request_fingerprint===j.fingerprint&&\n  m.result_retention==='archived'&&r?.id===profile.id&&r.material_identity_sha256===profile.material_identity_sha256&&\n  r.scope===profile.scope&&r.wasm_sha256===profile.wasm_sha256&&r.stdlib_sha256===profile.stdlib_sha256&&\n  Object.keys(r).length===5;\n}\nasync function rrCodecReceiptOk(j,known){\n if(!j)return true;\n const live=j.state==='queued'||j.state==='running';let p;\n if(live&&j.language==='site-wasi-python'&&typeof j.payload==='string'){\n  try{p=JSON.parse(j.payload);}catch{}\n }\n if(!rrCodecIntent(j,known,p))return true;\n if(!known||j.id!==known.id||j.request_id!==known.request_id||j.fingerprint!==known.fingerprint||\n    !l1AddedProfilesEnabled||known.local_codec_material!==j.local_codec_material||!rrCodecBindingMatches(j))return false;\n if(!live)return true;\n return p?.language==='site-wasi-python'&&p.inputs?.profile===j.execution_manifest?.runtime_profile?.id&&\n  await rrSha(j.payload)===known.fingerprint;\n}\nconst rrCodecRefusal=()=>({code:'pinned_runtime_unavailable',safe_to_retry:false,automatically_replayed:false});\n"
  ],
  [
   86,
   "",
   "  ...(wasi&&l1AddedProfile(a.inputs?.profile)?{runtime_profile:l1AddedProfile(a.inputs.profile)}:{}),\n"
  ],
  [
   93,
   "  ...(wasi?{python_version:'3.15.2',abi:'wasi_snapshot_preview1',limits:{fuel:a.inputs?.fuel??650000000,guest_linear_memory_bytes:100663296,stdout_bytes:4000,stderr_bytes:2000}}:{})};\n",
   "  ...(wasi?{python_version:a.inputs?.profile===l1CP313OptionalProfile.id?'3.13.18':'3.15.2',abi:'wasi_snapshot_preview1',limits:{fuel:a.inputs?.fuel??650000000,guest_linear_memory_bytes:100663296,stdout_bytes:4000,stderr_bytes:2000}}:{})};\n"
  ],
  [
   97,
   " if(!x)return {state:{active:null,past:[],requests:[]},etag:null};\n",
   " if(!x)return {state:{active:null,past:[],requests:[]},etag:null,missing:x===null};\n"
  ],
  [
   99,
   " state.requests??=[state.active,...state.past].filter(j=>j?.request_id&&j?.fingerprint).map(rrRequestMeta);\n",
   " state.requests??=[state.active,...state.past].filter(j=>j?.request_id&&j?.fingerprint).map(j=>rrRequestMeta(j,false));\n"
  ],
  [
   163,
   "",
   " if(!await rrCodecReceiptOk(j,known))throw Error('archive_integrity');\n"
  ],
  [
   169,
   " if(r.job_id!==j.id||r.attempt_id!==j.attempt_id||r.stop_observed!==true||\n",
   " if(r.job_id!==j.id||r.attempt_id!==j.attempt_id||r.stop_observed!==true||r.local_codec_material!==j.local_codec_material||\n"
  ],
  [
   205,
   " if(r.job_id!==j.id||r.attempt_id!==j.attempt_id||r.stop_observed!==true||r.finished_at!==j.finished_at||\n",
   " if(r.job_id!==j.id||r.attempt_id!==j.attempt_id||r.stop_observed!==true||r.local_codec_material!==j.local_codec_material||r.finished_at!==j.finished_at||\n"
  ],
  [
   218,
   "",
   "  if(!await rrCodecReceiptOk(j,cur.state.requests.find(x=>x.id===id)))return rrCodecRefusal();\n"
  ],
  [
   222,
   "  if(r.job_id!==id||r.attempt_id!==attempt||r.stop_observed!==true||!['succeeded','failed'].includes(r.outcome?.state))\n",
   "  if(r.job_id!==id||r.attempt_id!==attempt||r.stop_observed!==true||r.local_codec_material!==j.local_codec_material||!['succeeded','failed'].includes(r.outcome?.state))\n"
  ],
  [
   235,
   "",
   " if(!await rrCodecReceiptOk(j,state.requests.find(x=>x.id===id)))return rrCodecRefusal();\n"
  ],
  [
   307,
   "  stop_observed:true,finished_at:finished,outcome}),{onlyIf:new Headers({'If-None-Match':'*'})});\n",
   "  stop_observed:true,finished_at:finished,outcome,...rrCodecTag(claim)}),{onlyIf:new Headers({'If-None-Match':'*'})});\n"
  ],
  [
   365,
   "",
   "const rrRecoveryProbeBuckets=new WeakSet();\n"
  ],
  [
   386,
   "",
   " rrRecoveryProbeBuckets.add(testBucket);\n"
  ],
  [
   422,
   "",
   " if(opts?.profile===l1CP313OptionalProfile.id&&(!l1CP313ProfileEnabled||!l1ExactCP313Opts(opts)))return 'invalid_input';\n if(opts?.profile===l1L48OptionalProfile.id&&(!l1L48ProfileEnabled||!l1ExactL48Opts(opts)))return 'invalid_input';\n if(l1AddedProfile(opts?.profile)){\n  if(opts.profile!==l1LocalCodecProfile.id&&opts.profile!==l1CP313OptionalProfile.id&&opts.datasets!==undefined)return 'invalid_input';\n  if(Object.keys(opts).some(k=>!['profile','fuel','outputs','retain_result','datasets'].includes(k))||\n     opts.retain_result!==true||!Array.isArray(opts.outputs)||rrOutputsError(opts.outputs))return 'invalid_input';\n  const {profile:removed,...unchanged}=opts;opts=unchanged;\n }\n"
  ],
  [
   443,
   "",
   "  if((name==='runner_project_run'||name==='runner_dataset_run')&&l1AddedProfileRuntimes.has(a.inputs?.profile))return {code:'invalid_input'};\n  if(name==='runner_submit_site_wasi'&&l1RequiresAddedProfileGate(a.inputs?.profile)&&(!l1AddedProfilesEnabled||!l1AddedProfile(a.inputs.profile)))return {code:'invalid_input'};\n"
  ],
  [
   456,
   "   if(j&&(j.request_id!==known.request_id||j.fingerprint!==known.fingerprint))\n",
   "   if(j&&(!await rrCodecReceiptOk(j,known)||j.request_id!==known.request_id||j.fingerprint!==known.fingerprint))\n"
  ],
  [
   554,
   "    const {state,etag}=await rrRead(b);\n",
   "    const {state,etag,missing}=await rrRead(b);\n    // An uninitialized or incomplete ledger is not evidence of an idle existing slot.\n    const hasLedger=typeof etag==='string'&&etag.trim()!==''&&Object.hasOwn(state,'active')&&\n     (state.active===null||(typeof state.active==='object'&&!Array.isArray(state.active)));\n"
  ],
  [
   556,
   "    if(prior)return prior.fingerprint!==fingerprint?{code:'idempotency_conflict'}:{...rrInfo(prior),dispatch:rrDispatch(ctx,b,prior,sitePython)};\n",
   "    if(prior){\n     if(prior.fingerprint!==fingerprint)return {code:'idempotency_conflict'};\n     if(!await rrCodecReceiptOk(prior,state.requests.find(x=>x.id===prior.id)))return rrCodecRefusal();\n     if(!hasLedger&&rrResume(prior))return {code:'existing_ledger_unavailable'};\n     return {...rrInfo(prior),dispatch:hasLedger?rrDispatch(ctx,b,prior,sitePython):'not_needed'};\n    }\n"
  ],
  [
   559,
   "    if(state.active)return {code:'busy',active_job_id:state.active.id,active_state:rrState(state.active)};\n",
   "    // Only the existing, prefix-isolated recovery probe can start with no ledger.\n    if(!hasLedger&&!(missing===true&&rrRecoveryProbeBuckets.has(b)))return {code:'existing_ledger_unavailable'};\n    if(state.active!==null)return {code:'busy',active_job_id:state.active.id,active_state:rrState(state.active)};\n"
  ],
  [
   580,
   "    const j={id:rrNew(),...(execution_manifest?{execution_manifest}:{}),request_id:a.request_id,fingerprint,payload,state:'queued',submitted_at:Date.now(),...(versions?{file_versions:versions}:{}),...(rrIsSitePy(a.language)?{language:a.language}:{})};\n",
   "    const j={id:rrNew(),...(execution_manifest?{execution_manifest}:{}),\n      ...(a.language==='site-wasi-python'&&l1AddedProfile(a.inputs?.profile)?\n       {local_codec_material:l1AddedProfile(a.inputs.profile).material_identity_sha256}:{}),request_id:a.request_id,fingerprint,payload,state:'queued',submitted_at:Date.now(),...(versions?{file_versions:versions}:{}),...(rrIsSitePy(a.language)?{language:a.language}:{})};\n"
  ],
  [
   594,
   "",
   "  if(j&&!await rrCodecReceiptOk(j,retained))return rrCodecRefusal();\n"
  ]
 ],
 "w5": [
  [
   132,
   "    const r=await researchCall(env.PROBE_LOG,p.params.name,p.params.arguments,ctx,program=>program.language==='site-wasi-python'?(typeof l1LoadWasi==='undefined'?Promise.reject(Error('WASI bundle missing')):l1LoadWasi().then(m=>m.runWasi(program.code,{...program.inputs,workspaceFiles:program.workspaceFiles,datasetBytes:program.datasetBytes,datasetFiles:program.datasetFiles,projectFiles:program.projectFiles,dependencyFiles:program.dependencyFiles,directoryFiles:program.directoryFiles,dependencyBootstrap:program.dependencyBootstrap},env.PROBE_LOG))):(typeof l1LoadCPython==='undefined'?Promise.reject(Error('CPython bundle missing')):l1LoadCPython().then(m=>m.runUserSitePython(program,env.PROBE_LOG))));\n",
   "    // Pending provider proof: keep new admissions closed without changing stock ACL.\n    if(p.params.name==='runner_submit_site_wasi'&&l1RequiresAddedProfileGate(p.params.arguments?.inputs?.profile)&&\n       (!l1AddedProfilesEnabled||!l1AddedProfile(p.params.arguments.inputs.profile)||!l1CodecProfileOwnerVerified(req,env,ctx)))return fail(-32602,'Additional runtime not enabled');\n    const r=await researchCall(env.PROBE_LOG,p.params.name,p.params.arguments,ctx,program=>program.language==='site-wasi-python'&&program.inputs?.profile!==undefined?l1RunAddedProfile(program,env,req,ctx):program.language==='site-wasi-python'?(typeof l1LoadWasi==='undefined'?Promise.reject(Error('WASI bundle missing')):l1LoadWasi().then(m=>m.runWasi(program.code,{...program.inputs,workspaceFiles:program.workspaceFiles,datasetBytes:program.datasetBytes,datasetFiles:program.datasetFiles,projectFiles:program.projectFiles,dependencyFiles:program.dependencyFiles,directoryFiles:program.directoryFiles,dependencyBootstrap:program.dependencyBootstrap},env.PROBE_LOG))):(typeof l1LoadCPython==='undefined'?Promise.reject(Error('CPython bundle missing')):l1LoadCPython().then(m=>m.runUserSitePython(program,env.PROBE_LOG))));\n"
  ]
 ],
 "r6": [
  [
   62,
   "",
   "  const imgKind=rrImageKind(j,undefined,p);\n  if(imgKind<0||(imgKind===1&&(!IMAGE26_PROVIDER_SWITCH.owner_enabled||!IMAGE26_PROVIDER_SWITCH.dispatch_enabled)))\n   return rrHold('pinned_runtime_unavailable');\n  if(imgKind===0&&rrCodecIntent(j,undefined,p)&&\n     (!l1AddedProfilesEnabled||!rrCodecBindingMatches(j)||p.language!=='site-wasi-python'||p.inputs?.profile!==j.execution_manifest?.runtime_profile?.id))\n   return rrHold('pinned_runtime_unavailable');\n"
  ],
  [
   67,
   "const rrRequestMeta=j=>({request_id:j.request_id,id:j.id,fingerprint:j.fingerprint,submitted_at:j.submitted_at});\n",
   "const rrCodecTag=j=>j.local_codec_material===undefined?{}:{local_codec_material:j.local_codec_material};\nconst rrRequestMeta=(j,carryProfile=true)=>({request_id:j.request_id,id:j.id,fingerprint:j.fingerprint,submitted_at:j.submitted_at,\n ...(carryProfile?{...rrCodecTag(j),...(rrImageKind(j,undefined)===1?image26TerminalTag(j):{})}:{})});\n/* The Image Project slot is not the old inline codec registry. The new\n * sentinels cannot rename a legacy codec receipt or reinterpret data.profile\n * in the established separately normalized numerical engine. */\nfunction rrImageKind(j,known,p){\n const rows=[j,known].filter(x=>x!==null&&typeof x==='object');\n const labels=[];\n const own=(x,k)=>x&&Object.hasOwn(x,k);\n if(p===undefined&&typeof j?.payload==='string'&&j.payload.length<=100*1024){\n  try{p=JSON.parse(j.payload);}catch{}\n }\n if(p?.language==='site-wasi-python'&&p.inputs?.profile!==undefined)labels.push(p.inputs.profile);\n for(const x of rows)if(x.execution_manifest?.runtime_profile!==undefined)labels.push(x.execution_manifest?.runtime_profile?.id);\n const tag=rows.some(x=>own(x,'local_image26_project')||own(x,'local_image26_dispatch_owner'));\n if(!tag&&!labels.includes(IMAGE26_PROJECT_CONTRACT.id))return 0;\n return rows.some(x=>own(x,'local_codec_material'))||labels.some(id=>id!==IMAGE26_PROJECT_CONTRACT.id)?-1:1;\n}\nasync function rrCombinedReceiptOk(b,j,known,image26Resolver){\n const kind=rrImageKind(j,known);\n if(kind===0)return rrCodecReceiptOk(j,known);\n if(kind<0||!j)return false;\n const authority=await resolveImage26ProtectedAuthority(image26Resolver,b,rrBuild());\n if(j.state==='queued'||j.state==='running')return image26LiveReceiptMatches(authority,j,known);\n return image26SavedReceiptMatches(authority,j,known);\n}\nfunction rrCodecIntent(j,known,p){\n return known?.local_codec_material!==undefined||j?.local_codec_material!==undefined||\n   j?.execution_manifest?.runtime_profile!==undefined||\n   p?.language==='site-wasi-python'&&p.inputs?.profile!==undefined;\n}\nfunction rrCodecBindingMatches(j){\n const m=j.execution_manifest, r=m?.runtime_profile, profile=l1AddedProfile(r?.id);\n if(r?.id===l1CP313OptionalProfile.id&&!l1ExactCP313Manifest(m))return false;\n return !!profile&&j.language==='site-wasi-python'&&j.local_codec_material===profile.material_identity_sha256&&\n  m?.schema==='l1.execution/v1'&&m.runtime===j.language&&m.request_fingerprint===j.fingerprint&&\n  m.result_retention==='archived'&&r?.id===profile.id&&r.material_identity_sha256===profile.material_identity_sha256&&\n  r.scope===profile.scope&&r.wasm_sha256===profile.wasm_sha256&&r.stdlib_sha256===profile.stdlib_sha256&&\n  Object.keys(r).length===5;\n}\nasync function rrCodecReceiptOk(j,known){\n if(!j)return true;\n const live=j.state==='queued'||j.state==='running';let p;\n if(live&&j.language==='site-wasi-python'&&typeof j.payload==='string'){\n  try{p=JSON.parse(j.payload);}catch{}\n }\n if(!rrCodecIntent(j,known,p))return true;\n if(!known||j.id!==known.id||j.request_id!==known.request_id||j.fingerprint!==known.fingerprint||\n    !l1AddedProfilesEnabled||known.local_codec_material!==j.local_codec_material||!rrCodecBindingMatches(j))return false;\n if(!live)return true;\n return p?.language==='site-wasi-python'&&p.inputs?.profile===j.execution_manifest?.runtime_profile?.id&&\n  await rrSha(j.payload)===known.fingerprint;\n}\nconst rrCodecRefusal=()=>({code:'pinned_runtime_unavailable',safe_to_retry:false,automatically_replayed:false});\n"
  ],
  [
   86,
   "",
   "  ...(wasi&&l1AddedProfile(a.inputs?.profile)?{runtime_profile:l1AddedProfile(a.inputs.profile)}:{}),\n"
  ],
  [
   93,
   "  ...(wasi?{python_version:'3.15.2',abi:'wasi_snapshot_preview1',limits:{fuel:a.inputs?.fuel??650000000,guest_linear_memory_bytes:100663296,stdout_bytes:4000,stderr_bytes:2000}}:{})};\n",
   "  ...(wasi?{python_version:a.inputs?.profile===l1CP313OptionalProfile.id?'3.13.18':'3.15.2',abi:'wasi_snapshot_preview1',limits:{fuel:a.inputs?.fuel??650000000,guest_linear_memory_bytes:100663296,stdout_bytes:4000,stderr_bytes:2000}}:{})};\n"
  ],
  [
   97,
   " if(!x)return {state:{active:null,past:[],requests:[]},etag:null};\n",
   " if(!x)return {state:{active:null,past:[],requests:[]},etag:null,missing:x===null};\n"
  ],
  [
   99,
   " state.requests??=[state.active,...state.past].filter(j=>j?.request_id&&j?.fingerprint).map(rrRequestMeta);\n",
   " state.requests??=[state.active,...state.past].filter(j=>j?.request_id&&j?.fingerprint).map(j=>rrRequestMeta(j,false));\n"
  ],
  [
   107,
   "function rrDispatch(ctx,b,j,sitePython){\n",
   "function rrDispatch(ctx,b,j,sitePython,image26Resolver=null){\n"
  ],
  [
   110,
   " const task=new Promise(resolve=>setTimeout(resolve,1)).then(()=>rrRun(b,j.id,sitePython)).catch(()=>{});\n",
   " const task=new Promise(resolve=>setTimeout(resolve,1)).then(()=>rrRun(b,j.id,sitePython,image26Resolver)).catch(()=>{});\n"
  ],
  [
   159,
   "async function rrReadArchived(b,known){\n",
   "async function rrReadArchived(b,known,image26Resolver=null){\n"
  ],
  [
   163,
   "",
   " if(!await rrCombinedReceiptOk(b,j,known,image26Resolver))throw Error('archive_integrity');\n"
  ],
  [
   169,
   " if(r.job_id!==j.id||r.attempt_id!==j.attempt_id||r.stop_observed!==true||\n",
   " if(r.job_id!==j.id||r.attempt_id!==j.attempt_id||r.stop_observed!==true||r.local_codec_material!==j.local_codec_material||\n    (rrImageKind(j,known)===1&&!image26TerminalMatches(j,r))||\n"
  ],
  [
   205,
   " if(r.job_id!==j.id||r.attempt_id!==j.attempt_id||r.stop_observed!==true||r.finished_at!==j.finished_at||\n    r.outcome?.state!=='succeeded'||JSON.stringify(named?r.outcome?.result?.binary_outputs?.find(x=>x.name===name):r.outcome?.result?.binary_artifact)!==JSON.stringify(m))\n",
   " if(r.job_id!==j.id||r.attempt_id!==j.attempt_id||r.stop_observed!==true||r.local_codec_material!==j.local_codec_material||r.finished_at!==j.finished_at||\n    (rrImageKind(j,undefined)===1&&!image26TerminalMatches(j,r))||r.outcome?.state!=='succeeded'||JSON.stringify(named?r.outcome?.result?.binary_outputs?.find(x=>x.name===name):r.outcome?.result?.binary_artifact)!==JSON.stringify(m))\n"
  ],
  [
   214,
   "async function rrPublishTerminal(b,id,attempt){\n",
   "async function rrPublishTerminal(b,id,attempt,image26Authority=null){\n"
  ],
  [
   218,
   "",
   "  const known=cur.state.requests.find(x=>x.id===id), imgKind=rrImageKind(j,known);\n  if(imgKind===0){if(!await rrCodecReceiptOk(j,known))return rrCodecRefusal();}\n  else if(imgKind!==1||!await admitImage26StockDispatch(image26Authority,j,known))\n   return {...rrInfo(j),...holdImage26StockDispatch()};\n"
  ],
  [
   222,
   "  if(r.job_id!==id||r.attempt_id!==attempt||r.stop_observed!==true||!['succeeded','failed'].includes(r.outcome?.state))\n",
   "  if(r.job_id!==id||r.attempt_id!==attempt||r.stop_observed!==true||r.local_codec_material!==j.local_codec_material||\n     (imgKind===1&&!image26TerminalMatches(j,r))||!['succeeded','failed'].includes(r.outcome?.state))\n"
  ],
  [
   232,
   "async function rrRun(b,id,sitePython){\n",
   "async function rrRun(b,id,sitePython,image26Resolver=null){\n"
  ],
  [
   235,
   "",
   " const known=state.requests.find(x=>x.id===id),imgKind=rrImageKind(j,known);\n if(imgKind===0){if(!await rrCodecReceiptOk(j,known))return rrCodecRefusal();}\n else if(imgKind<0)return {...rrInfo(j),...holdImage26StockDispatch()};\n"
  ],
  [
   236,
   " if(j===state.active&&j.state==='running'&&j.attempt_id)return rrPublishTerminal(b,id,j.attempt_id);\n",
   " let image26Authority=null,image26Admission=null,image26Ticket=null,image26VerifyCurrent=null;\n if(imgKind===1){\n  image26Authority=await resolveImage26ProtectedAuthority(image26Resolver,b,rrBuild());\n  if(j!==state.active){\n   if(!image26SavedReceiptMatches(image26Authority,j,known))return {...rrInfo(j),...holdImage26StockDispatch()};\n   return rrInfo(j);\n  }\n  image26Admission=await admitImage26StockDispatch(image26Authority,j,known);\n  if(!image26Admission)return {...rrInfo(j),...holdImage26StockDispatch()};\n }\n if(j===state.active&&j.state==='running'&&j.attempt_id)return rrPublishTerminal(b,id,j.attempt_id,image26Authority);\n"
  ],
  [
   240,
   "",
   " if(image26Admission){\n  image26Ticket=bindImage26CasWinner(image26Admission,claim);\n  if(!image26Ticket)return {...rrInfo(claim),...holdImage26StockDispatch()};\n  image26VerifyCurrent=async()=>{\n   const snapshot=(await rrRead(b)).state;\n   const receipt=snapshot.requests.find(x=>x.id===id);\n   return rrImageKind(snapshot.active,receipt)===1&&image26ExactActiveAttempt(image26Ticket,snapshot.active,receipt,Date.now());\n  };\n  if(!await image26VerifyCurrent())return {...rrInfo(claim),...holdImage26StockDispatch()};\n }\n"
  ],
  [
   253,
   "   if(program.inputs.directory_dependency_id)program.directoryFiles=await l1LoadDirectory(b,program.inputs.directory_dependency_id);\n",
   "   if(program.inputs.directory_dependency_id){\n    if(image26Ticket&&!await image26VerifyCurrent())return {...rrInfo(claim),...holdImage26StockDispatch()};\n    program.directoryFiles=await l1LoadDirectory(b,program.inputs.directory_dependency_id);\n   }\n"
  ],
  [
   267,
   "",
   "    if(image26Ticket&&!await image26VerifyCurrent())return {...rrInfo(claim),...holdImage26StockDispatch()};\n"
  ],
  [
   273,
   "   const ran=sitePython?await sitePython(program):{exit_code:1,stdout:'',stderr:'site_python_unavailable',runtime:'site_worker',language:'site-python'};\n",
   "   let ran;\n   if(image26Ticket){\n    const selected=await executeImage26VerifiedAttempt(image26Ticket,program,b,image26VerifyCurrent);\n    if(selected.held||!await image26VerifyCurrent())return {...rrInfo(claim),...holdImage26StockDispatch()};\n    ran=selected.result;\n   }else ran=sitePython?await sitePython(program):{exit_code:1,stdout:'',stderr:'site_python_unavailable',runtime:'site_worker',language:'site-python'};\n"
  ],
  [
   303,
   "",
   " if(image26Ticket&&!await image26VerifyCurrent())return {...rrInfo(claim),...holdImage26StockDispatch()};\n"
  ],
  [
   307,
   "  stop_observed:true,finished_at:finished,outcome}),{onlyIf:new Headers({'If-None-Match':'*'})});\n return rrPublishTerminal(b,id,claim.attempt_id);\n",
   "  stop_observed:true,finished_at:finished,outcome,...rrCodecTag(claim),...(image26Ticket?image26TerminalTag(claim):{})}),{onlyIf:new Headers({'If-None-Match':'*'})});\n return rrPublishTerminal(b,id,claim.attempt_id,image26Authority);\n"
  ],
  [
   365,
   "",
   "const rrRecoveryProbeBuckets=new WeakSet();\n"
  ],
  [
   386,
   "",
   " rrRecoveryProbeBuckets.add(testBucket);\n"
  ],
  [
   422,
   "",
   " if(opts?.profile===l1CP313OptionalProfile.id&&(!l1CP313ProfileEnabled||!l1ExactCP313Opts(opts)))return 'invalid_input';\n if(opts?.profile===l1L48OptionalProfile.id&&(!l1L48ProfileEnabled||!l1ExactL48Opts(opts)))return 'invalid_input';\n if(l1AddedProfile(opts?.profile)){\n  if(opts.profile!==l1LocalCodecProfile.id&&opts.profile!==l1CP313OptionalProfile.id&&opts.datasets!==undefined)return 'invalid_input';\n  if(Object.keys(opts).some(k=>!['profile','fuel','outputs','retain_result','datasets'].includes(k))||\n     opts.retain_result!==true||!Array.isArray(opts.outputs)||rrOutputsError(opts.outputs))return 'invalid_input';\n  const {profile:removed,...unchanged}=opts;opts=unchanged;\n }\n"
  ],
  [
   437,
   "export async function researchCall(b,name,a,ctx,sitePython){\n",
   "export async function researchCall(b,name,a,ctx,sitePython,image26Resolver=null){\n"
  ],
  [
   443,
   "",
   "  const image26Requested=name==='runner_project_run'&&image26ProjectRequestIsExplicit(a);\n  const image26Authority=image26Requested?await resolveImage26ProtectedAuthority(image26Resolver,b,rrBuild()):null;\n  const image26Decision=image26Requested?image26ProjectSubmissionDecision(name,a,image26Authority!==null):null;\n  if(image26Decision?.refusal)return image26Decision.refusal;\n  const image26Plan=image26Decision?.plan??null;\n  if((name==='runner_project_run'||name==='runner_dataset_run')&&l1AddedProfileRuntimes.has(a.inputs?.profile))return {code:'invalid_input'};\n  if(name==='runner_submit_site_wasi'&&l1RequiresAddedProfileGate(a.inputs?.profile)&&(!l1AddedProfilesEnabled||!l1AddedProfile(a.inputs.profile)))return {code:'invalid_input'};\n"
  ],
  [
   455,
   "   const j=rrFind(state,known.id)??await rrReadArchived(b,known);\n   if(j&&(j.request_id!==known.request_id||j.fingerprint!==known.fingerprint))\n",
   "   const j=rrFind(state,known.id)??await rrReadArchived(b,known,image26Resolver);\n   if(j&&(!await rrCombinedReceiptOk(b,j,known,image26Resolver)||j.request_id!==known.request_id||j.fingerprint!==known.fingerprint))\n"
  ],
  [
   489,
   "   const invalid=rrWasiOptionsError(opts);if(invalid)return {code:invalid};\n",
   "   const invalid=rrWasiOptionsError(image26Plan?.inputs_for_stock_validation??opts);if(invalid)return {code:invalid};\n"
  ],
  [
   547,
   "    const invalid=rrWasiOptionsError(a.inputs??{});if(invalid)return {code:invalid};\n",
   "    const invalid=rrWasiOptionsError(image26Plan?.inputs_for_stock_validation??(a.inputs??{}));if(invalid)return {code:invalid};\n"
  ],
  [
   554,
   "    const {state,etag}=await rrRead(b);\n",
   "    const {state,etag,missing}=await rrRead(b);\n    // An uninitialized or incomplete ledger is not evidence of an idle existing slot.\n    const hasLedger=typeof etag==='string'&&etag.trim()!==''&&Object.hasOwn(state,'active')&&\n     (state.active===null||(typeof state.active==='object'&&!Array.isArray(state.active)));\n"
  ],
  [
   556,
   "    if(prior)return prior.fingerprint!==fingerprint?{code:'idempotency_conflict'}:{...rrInfo(prior),dispatch:rrDispatch(ctx,b,prior,sitePython)};\n",
   "    if(prior){\n     if(prior.fingerprint!==fingerprint)return {code:'idempotency_conflict'};\n     if(!await rrCombinedReceiptOk(b,prior,state.requests.find(x=>x.id===prior.id),image26Resolver))return rrCodecRefusal();\n     if(!hasLedger&&rrResume(prior))return {code:'existing_ledger_unavailable'};\n     return {...rrInfo(prior),dispatch:hasLedger?rrDispatch(ctx,b,prior,sitePython,image26Resolver):'not_needed'};\n    }\n"
  ],
  [
   558,
   "    if(known){if(known.fingerprint!==fingerprint)return {code:'idempotency_conflict'};const archived=await rrReadArchived(b,known);return archived?{...rrInfo(archived),dispatch:'not_needed'}:rrLostReceipt(known);}\n    if(state.active)return {code:'busy',active_job_id:state.active.id,active_state:rrState(state.active)};\n",
   "    if(known){if(known.fingerprint!==fingerprint)return {code:'idempotency_conflict'};const archived=await rrReadArchived(b,known,image26Resolver);return archived?{...rrInfo(archived),dispatch:'not_needed'}:rrLostReceipt(known);}\n    // Only the existing, prefix-isolated recovery probe can start with no ledger.\n    if(!hasLedger&&!(missing===true&&rrRecoveryProbeBuckets.has(b)))return {code:'existing_ledger_unavailable'};\n    if(state.active!==null)return {code:'busy',active_job_id:state.active.id,active_state:rrState(state.active)};\n"
  ],
  [
   580,
   "    const j={id:rrNew(),...(execution_manifest?{execution_manifest}:{}),request_id:a.request_id,fingerprint,payload,state:'queued',submitted_at:Date.now(),...(versions?{file_versions:versions}:{}),...(rrIsSitePy(a.language)?{language:a.language}:{})};\n    if(await rrWrite(b,{...state,active:j,requests:[...state.requests,rrRequestMeta(j)]},etag))return {...rrInfo(j),dispatch:rrDispatch(ctx,b,j,sitePython)};\n",
   "    let imgAccepted;\n    if(image26Plan){\n     if(!execution_manifest)return {code:'invalid_project_input'};\n     execution_manifest.runtime_profile=image26Plan.project_profile;\n     try{\n      const verified=await checkExactImage26StockBinding(image26Plan,payload,execution_manifest);\n      imgAccepted={local_image26_project:verified.local_image26_project,...image26AcceptedOwnerFields(image26Authority,fingerprint)};\n     }catch{return {code:'invalid_project_input'};}\n    }\n    const j={id:rrNew(),...(execution_manifest?{execution_manifest}:{}),...(imgAccepted??{}),\n      ...(a.language==='site-wasi-python'&&l1AddedProfile(a.inputs?.profile)?\n       {local_codec_material:l1AddedProfile(a.inputs.profile).material_identity_sha256}:{}),request_id:a.request_id,fingerprint,payload,state:'queued',submitted_at:Date.now(),...(versions?{file_versions:versions}:{}),...(rrIsSitePy(a.language)?{language:a.language}:{})};\n    if(await rrWrite(b,{...state,active:j,requests:[...state.requests,rrRequestMeta(j)]},etag))return {...rrInfo(j),dispatch:rrDispatch(ctx,b,j,sitePython,image26Resolver)};\n"
  ],
  [
   591,
   "  if(name==='runner_continue')return await rrRun(b,a.job_id,sitePython);\n",
   "  if(name==='runner_continue')return await rrRun(b,a.job_id,sitePython,image26Resolver);\n"
  ],
  [
   593,
   "  const j=rrFind(state,a.job_id)??await rrReadArchived(b,retained);\n",
   "  const j=rrFind(state,a.job_id)??await rrReadArchived(b,retained,image26Resolver);\n  if(j&&!await rrCombinedReceiptOk(b,j,retained,image26Resolver))return rrCodecRefusal();\n"
  ]
 ],
 "w6": [
  [
   132,
   "    const r=await researchCall(env.PROBE_LOG,p.params.name,p.params.arguments,ctx,program=>program.language==='site-wasi-python'?(typeof l1LoadWasi==='undefined'?Promise.reject(Error('WASI bundle missing')):l1LoadWasi().then(m=>m.runWasi(program.code,{...program.inputs,workspaceFiles:program.workspaceFiles,datasetBytes:program.datasetBytes,datasetFiles:program.datasetFiles,projectFiles:program.projectFiles,dependencyFiles:program.dependencyFiles,directoryFiles:program.directoryFiles,dependencyBootstrap:program.dependencyBootstrap},env.PROBE_LOG))):(typeof l1LoadCPython==='undefined'?Promise.reject(Error('CPython bundle missing')):l1LoadCPython().then(m=>m.runUserSitePython(program,env.PROBE_LOG))));\n",
   "    // Pending provider proof: keep new admissions closed without changing stock ACL.\n    if(p.params.name==='runner_submit_site_wasi'&&l1RequiresAddedProfileGate(p.params.arguments?.inputs?.profile)&&\n       (!l1AddedProfilesEnabled||!l1AddedProfile(p.params.arguments.inputs.profile)||!l1CodecProfileOwnerVerified(req,env,ctx)))return fail(-32602,'Additional runtime not enabled');\n     // Existing protected owner hook is null in this unshipped local entry.\n     const image26Resolver=IMAGE26_BUILD_PROTECTED_BINDER?.(req,env,ctx)??null;\n    const r=await researchCall(env.PROBE_LOG,p.params.name,p.params.arguments,ctx,program=>program.language==='site-wasi-python'&&image26ProjectRequestIsExplicit(program)?Promise.reject(Error('image26_stock_project_selection_required')):program.language==='site-wasi-python'&&program.inputs?.profile!==undefined?l1RunAddedProfile(program,env,req,ctx):program.language==='site-wasi-python'?(typeof l1LoadWasi==='undefined'?Promise.reject(Error('WASI bundle missing')):l1LoadWasi().then(m=>m.runWasi(program.code,{...program.inputs,workspaceFiles:program.workspaceFiles,datasetBytes:program.datasetBytes,datasetFiles:program.datasetFiles,projectFiles:program.projectFiles,dependencyFiles:program.dependencyFiles,directoryFiles:program.directoryFiles,dependencyBootstrap:program.dependencyBootstrap},env.PROBE_LOG))):(typeof l1LoadCPython==='undefined'?Promise.reject(Error('CPython bundle missing')):l1LoadCPython().then(m=>m.runUserSitePython(program,env.PROBE_LOG))),image26Resolver);\n"
  ]
 ]
};
const PRELUDE="import l1FixedModule from \"./l1-fixed.wasm\";\nconst l1LoadCPython=()=>import(\"./cpython-probe.mjs\"); const l1LoadWasi=()=>import(\"./wasi/runner.mjs\"); const l1LoadWasiArchiveSpec=async()=> (await import(\"./wasi/archive-spec.mjs\")).archiveSpec;\n";
const FIVE_OPTIONAL_REGISTRY_TEMPLATE="const l1LocalCodecProfile=Object.freeze({\"id\":\"codec-cp315-no-plot-v1\",\"material_identity_sha256\":\"3c4b54b9cd3f448b7cee944cea1e224541f3f6bd462569850f1c43a71cf4b03a\",\"scope\":\"pending-verified-existing-owner-no-plot\",\"stdlib_sha256\":\"6633690a65db218bed9f821799b6b8ab9333cd6aa0f9673479a62f1342a929a1\",\"wasm_sha256\":\"a597872b41231146c7a8441a6c2ee3c965ca727b56af10ab45858dcf12620030\"});\nconst l1LoadCodecProfile=()=>import(\"./wasi/codec-opt-in-runner.mjs\");\nconst l1CodecProfileOwnerVerified=(req,env,ctx)=>false;\nconst l1AddedProfilesEnabled=false;\nconst l1NumPyOptionalProfile=Object.freeze({\"id\":\"numpy-254-openblas034-no-plot-v1\",\"material_identity_sha256\":\"99d97fd7ba4979e57484d29af0404a23bf78fa07b6440e192cc4bebd810aa214\",\"scope\":\"pending-verified-existing-owner-no-plot\",\"stdlib_sha256\":\"a865960dcba62a30674c529d1ca15bbb1316c9a65756c12041be503a79ca3206\",\"wasm_sha256\":\"fe5c270d023cb4baa3984fccbad8c6f3ad6a0dfe7656dab7f548fbd5cfd9b10a\"});\nconst l1ZarrOptionalProfile=Object.freeze({\"id\":\"zarr-308-numcodecs0171-no-plot-v1\",\"material_identity_sha256\":\"07031fd3eeb22134d1b9ee601606555792c127c9fc6594a409dd69d8ff56d4f9\",\"scope\":\"pending-verified-existing-owner-no-plot\",\"stdlib_sha256\":\"48945234471a206b2abd7fa5839aca625292141848eb6e1b28fbbc5e2f482dc4\",\"wasm_sha256\":\"c7ec782da374f702cdebc4bbd0ec8ab6a1b5b85392802c454c16a66880ff818c\"});\nconst l1L48OptionalProfile=Object.freeze({\"id\":\"pyamg530-scipy1181-l48-no-plot-v1\",\"material_identity_sha256\":\"201cb62afb31235160b478d85a5161274d08f5a7f068b5bac5c265058512262c\",\"scope\":\"pending-verified-existing-owner-no-plot\",\"stdlib_sha256\":\"f4921d14d8fe58a98364193bda9c0da54e3e41d5fbed972e13277990c852c8ed\",\"wasm_sha256\":\"00686b30a09e27d3393ec57518066ba23da5562e0be25c1cf37fe888b3a929b5\"});\nconst l1L48ProfileEnabled=false;\nconst l1CP313OptionalProfile=Object.freeze({\"id\":\"numpy-246-cp31318-no-plot-v1\",\"material_identity_sha256\":\"c65f72449f3edbd54ce3afe5f883f8949df9da53d4e0791a0957ac7d4c501856\",\"scope\":\"pending-verified-existing-owner-no-plot\",\"stdlib_sha256\":\"c6ab48c6bad53e3bed9dd32ace1499065c468e1ff47baf27320c02714b871664\",\"wasm_sha256\":\"6f8ebb90b05d02d6b59308c43d6a203e595c1c5f1b76f854af36833fc81b019c\"});\nconst l1CP313ProfileEnabled=false;\nconst l1CP313Input=Object.freeze(__LX_PRIVATE_CP313_DATASET__);\nconst l1CP313Outputs=Object.freeze([{\"max_bytes\":1024,\"name\":\"fft2-c128le\"},{\"max_bytes\":1024,\"name\":\"spectral-shape-metrics\"}]);\nconst l1CP313Fixture=Object.freeze(__LX_PRIVATE_CP313_FIXTURE__);\nfunction l1SameCP313Outputs(x,manifest){\n if(!Array.isArray(x)||x.length!==l1CP313Outputs.length)return false;\n return x.every((v,i)=>{\n  const q=l1CP313Outputs[i];\n  return v&&typeof v==='object'&&!Array.isArray(v)&&Object.keys(v).length===(manifest?3:2)&&\n    v.name===q.name&&v.max_bytes===q.max_bytes&&(!manifest||v.mime_type==='application/octet-stream');\n });\n}\nfunction l1SameCP313Input(a,manifest){\n if(!Array.isArray(a)||a.length!==1)return false;\n const v=a[0], q=l1CP313Input;\n return v&&typeof v==='object'&&!Array.isArray(v)&&Object.keys(v).length===5&&\n  v.name===q.name&&v.dataset_id===q.dataset_id&&v.sha256===q.sha256&&\n  (manifest?v.offset_bytes===q.offset&&v.length_bytes===q.length:v.offset===q.offset&&v.length===q.length);\n}\nfunction l1ExactCP313Opts(o){\n return !!o&&o.profile===l1CP313OptionalProfile.id&&o.fuel===650000000&&o.retain_result===true&&\n  !Object.keys(o).some(k=>!['profile','fuel','retain_result','outputs','datasets'].includes(k))&&\n  l1SameCP313Outputs(o.outputs,false)&&l1SameCP313Input(o.datasets,false);\n}\nfunction l1ExactCP313Manifest(m){\n return !!m&&m.python_version==='3.13.18'&&m.abi==='wasi_snapshot_preview1'&&\n  m.limits?.fuel===650000000&&m.limits?.guest_linear_memory_bytes===100663296&&\n  m.source_sha256===l1CP313Fixture[1]&&l1SameCP313Outputs(m.outputs,true)&&l1SameCP313Input(m.datasets,true);\n}\nfunction l1ExactL48Opts(o){\n if(!o||o.profile!==l1L48OptionalProfile.id||o.fuel!==650000000||o.retain_result!==true||\n    Object.keys(o).some(k=>!['profile','fuel','retain_result','outputs'].includes(k))||\n    !Array.isArray(o.outputs)||o.outputs.length!==2)return false;\n const want=[['metrics',4096],['solution-f64le',32768]];\n return o.outputs.every((q,i)=>q&&typeof q==='object'&&!Array.isArray(q)&&\n  Object.keys(q).length===2&&q.name===want[i][0]&&q.max_bytes===want[i][1]);\n}\nconst l1AddedProfileRuntimes=new Map([\n [l1LocalCodecProfile.id,{material:l1LocalCodecProfile,load:l1LoadCodecProfile,entry:\"runCodecProfile\"}],\n [l1NumPyOptionalProfile.id,{material:l1NumPyOptionalProfile,load:()=>import(\"./wasi/numpy-opt-in-runner.mjs\"),entry:\"runOptInProfile\"}],\n [l1ZarrOptionalProfile.id,{material:l1ZarrOptionalProfile,load:()=>import(\"./wasi/zarr-opt-in-runner.mjs\"),entry:\"runOptInProfile\"}],\n [l1L48OptionalProfile.id,{material:l1L48OptionalProfile,load:()=>import(\"./wasi/pyamg-l48-opt-in-runner.mjs\"),entry:\"runOptInProfile\"}],\n [l1CP313OptionalProfile.id,{material:l1CP313OptionalProfile,load:()=>import(\"./wasi/numpy246-cp31318-opt-in-runner.mjs\"),entry:\"runOptInProfile\"}],\n]);\nconst l1AddedProfile=id=>id===l1CP313OptionalProfile.id&&!l1CP313ProfileEnabled?undefined:\n id===l1L48OptionalProfile.id&&!l1L48ProfileEnabled?undefined:l1AddedProfileRuntimes.get(id)?.material;\n// Raw MCP selection: the established NumPy alternate normalizes to site-numpy-profile.\nconst l1RequiresAddedProfileGate=id=>id!==undefined&&id!=='numpy';\nfunction l1RunAddedProfile(program,env,req,ctx){\n const r=l1AddedProfileRuntimes.get(program.inputs?.profile);\n if(!l1AddedProfilesEnabled||!r||!l1AddedProfile(program.inputs?.profile)||!l1CodecProfileOwnerVerified(req,env,ctx))\n  return Promise.reject(Error('additional_runtime_disabled'));\n return r.load().then(m=>m[r.entry](program,env.PROBE_LOG));\n}\n";
const IMAGE_ONLY_IMPORTS="import {IMAGE26_PROJECT_CONTRACT, IMAGE26_PROVIDER_SWITCH, image26ProjectSubmissionDecision,\n checkExactImage26StockBinding} from \"./image26-project-selector-disabled.mjs\";\nimport {IMAGE26_BUILD_PROTECTED_BINDER} from \"./image26-project-build-protected-binder.mjs\";\nimport {image26ProjectRequestIsExplicit,resolveImage26ProtectedAuthority,image26AcceptedOwnerFields,\n holdImage26StockDispatch,admitImage26StockDispatch,bindImage26CasWinner,image26ExactActiveAttempt,\n executeImage26VerifiedAttempt,image26LiveReceiptMatches,image26SavedReceiptMatches,image26TerminalTag,\n image26TerminalMatches} from \"./image26-project-dispatch-ready.mjs\";\n";
const LEGACY_NORMALIZATION=[["mod.runFixedNumpy?.()","mod.runFixedNumpy?.(env.PROBE_LOG)"],["mod.runFixedPython()","mod.runFixedPython(env.PROBE_LOG)"],["m.runUserSitePython(program)","m.runUserSitePython(program,env.PROBE_LOG)"]];
const PIN_OLD=[122461,"b534014f0ce1419a4a10d1df580e288d0290c6b5fc49aea637c70e2a172cc189"];
const CASE_PIN=[912,"001e1f97829bb120d0ed233371a99f0777e949606407d9bcb3ba442f4afc6b46"];
const SELECTOR_TEMPLATE_PIN=[10285,"71d7364d1f10c3ffb9aab80404243811762eadb93c805b9017949b1bde628b10"];
const hex=s=>createHash("sha256").update(s).digest("hex");
const actual=s=>[Buffer.byteLength(s,"utf8"),hex(s)];
const rows=s=>s.match(/[^\n]*\n|[^\n]+$/g)||[];
const exact=(s,old,candidate)=>{
 assert.equal(s.split(old).length,2,"immutable single source seam");
 return s.replace(old,()=>candidate);
};
function apply(source,changes){
 const original=rows(source),output=[];let i=0;
 for(const [at,before,after] of changes){
  const n=rows(before).length;
  assert(Number.isSafeInteger(at)&&at>=i&&at+n<=original.length);
  assert.equal(original.slice(at,at+n).join(""),before);
  output.push(original.slice(i,at).join(""),after);i=at+n;
 }
 output.push(original.slice(i).join(""));
 return output.join("");
}
function inverse(spans){
 let displacement=0;
 return spans.map(([at,from,to])=>{
  const x=[at+displacement,to,from];
  displacement+=rows(to).length-rows(from).length;
  return x;
 });
}
function generatedOps(html){
 const sha=t=>{
  const m=html.match(new RegExp("<"+t+">([\\s\\S]*?)</"+t+">"));
  assert(m);return createHash("sha256").update(m[1]).digest("base64");
 };
 const csp="default-src 'none'; style-src 'sha256-"+sha("style")+"'; script-src 'sha256-"+sha("script")+
 "'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'self' https://chatgpt.com";
 return "const lxOpsPage="+JSON.stringify(html)+";\nconst lxOpsCSP="+JSON.stringify(csp)+";\n";
}
export const exactCanonicalSourcePins=Object.freeze(Object.fromEntries(
 Object.entries(SOURCE_PINS).map(([k,v])=>[k,Object.freeze(v)])));
/* Build-host only. The case file and locally tested compiled identities are
 * not published. There is no fallback, fixture generator, or enable switch. */
export const exactPrivateCaseManifestPin=Object.freeze(CASE_PIN.slice());
export const exactPublicSelectorTemplatePin=Object.freeze(SELECTOR_TEMPLATE_PIN.slice());
const approvedCases=new WeakSet();
function exactKeys(o,want){
 return o!==null&&typeof o==="object"&&!Array.isArray(o)&&
  Object.keys(o).sort().join(",")===want.slice().sort().join(",");
}
const isDigest=s=>typeof s==="string"&&/^[a-f0-9]{64}$/.test(s);
const isPair=(x,max)=>Array.isArray(x)&&x.length===2&&Number.isSafeInteger(x[0])&&x[0]>0&&x[0]<=max&&isDigest(x[1]);
function freezeCase(x){
 if(x!==null&&typeof x==="object"){
  for(const v of Object.values(x))freezeCase(v);
  Object.freeze(x);
 }
 return x;
}
export function acceptExactPrivateCaseManifest(privateBytes){
 assert(Buffer.isBuffer(privateBytes),"the exact separately approved private build input is required");
 assert.deepEqual([privateBytes.byteLength,hex(privateBytes)],CASE_PIN,"private case manifest differs from reviewed bytes");
 const c=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(privateBytes));
 assert(exactKeys(c,["schema","image","cp313_source_fixture","expected_renderings"])&&
  c.schema==="lx.private.gpt-sites.runtime.case-bindings/v1","invalid case file shape");
 assert(exactKeys(c.image,["project","mask","lxdir","detached_contract","material_identity_sha256"])&&
  isPair(c.image.project,64*1024)&&isPair(c.image.mask,64*1024)&&isPair(c.image.lxdir,2*1024*1024)&&
  isPair(c.image.detached_contract,64*1024)&&isDigest(c.image.material_identity_sha256)&&
  isPair(c.cp313_source_fixture,16*1024));
 assert(exactKeys(c.expected_renderings,["image_selector","five_comparison_entry","single_six_entry"])&&
  Object.values(c.expected_renderings).every(x=>isPair(x,512*1024)));
 freezeCase(c);approvedCases.add(c);return c;
}
function requireApprovedCase(c){
 assert(approvedCases.has(c),"no exact independently supplied private case input");
 return c;
}
export function renderImage26Selector(template,c){
 requireApprovedCase(c);assert(typeof template==="string");
 assert.deepEqual(actual(template),SELECTOR_TEMPLATE_PIN,"public selector template changed");
 const t=(x)=>"["+String.fromCharCode(10)+"  "+x[0]+","+String.fromCharCode(10)+"  "+JSON.stringify(x[1])+String.fromCharCode(10)+" ]";
 let generated=template;
 for(const [token,k] of [
  ["__LX_PRIVATE_PROJECT_TUPLE__","project"],["__LX_PRIVATE_MASK_TUPLE__","mask"],
  ["__LX_PRIVATE_DIRECTORY_TUPLE__","lxdir"],["__LX_PRIVATE_DERIVATION_TUPLE__","detached_contract"]
 ])generated=exact(generated,JSON.stringify(token),t(c.image[k]));
 generated=exact(generated,JSON.stringify("__LX_PRIVATE_MATERIAL_ID__"),JSON.stringify(c.image.material_identity_sha256));
 assert(!generated.includes("__LX_PRIVATE_"));
 assert.deepEqual(actual(generated),c.expected_renderings.image_selector,"full historical selector is not exactly reproduced");
 return generated;
}
function renderFiveRegistry(c){
 const mask=c.image.mask;
 let source=exact(FIVE_OPTIONAL_REGISTRY_TEMPLATE,"__LX_PRIVATE_CP313_DATASET__",
  JSON.stringify({dataset_id:mask[1],length:mask[0],name:"legacy-image-mask",offset:0,sha256:mask[1]}));
 source=exact(source,"__LX_PRIVATE_CP313_FIXTURE__",JSON.stringify(c.cp313_source_fixture));
 assert(!source.includes("__LX_PRIVATE_"));return source;
}
export function composeFromCanonicalSource(source,c){
 requireApprovedCase(c);
 const registry=renderFiveRegistry(c),pins=c.expected_renderings;
 assert(source&&Object.keys(source).sort().join(",")===Object.keys(SOURCE_PINS).sort().join(","),"fixed canonical source set only");
 for(const [k,p] of Object.entries(SOURCE_PINS)){
  assert(typeof source[k]==="string");assert.deepEqual(actual(source[k]),p,"source changed: "+k);
 }
 const support=["numeric.mjs","l1-script.mjs","multipart-probe.mjs","runner-diagnostics.mjs","transfer-session.mjs"]
  .map(k=>source[k]).join("")+
  source["project-bundle.mjs"].split("\n").slice(1).filter(x=>!x.startsWith("export {")).join("\n")+
  source["ops-dashboard.mjs"]+generatedOps(source["ops-dashboard.html"]);
 const stockRunner=source["research-runner.mjs"].split("\n").slice(6)
  .filter(x=>!x.startsWith("export {l1TransferRawPut} from ")).join("\n");
 let stockWorker=source["worker.mjs"].split("\n").slice(2).join("\n");
 for(const [a,b] of LEGACY_NORMALIZATION)stockWorker=exact(stockWorker,a,b);
 const original=PRELUDE+support+stockRunner+stockWorker;
 assert.deepEqual(actual(original),PIN_OLD);
 // The earlier exact five -- never read its rendered file as a build input.
 // The pure reconstruction exists only for reverse/static verification.
 const fiveRunner=apply(stockRunner,SPANS.r5),fiveWorker=apply(stockWorker,SPANS.w5);
 const five=PRELUDE+registry+support+fiveRunner+fiveWorker;
 assert.deepEqual(actual(five),pins.five_comparison_entry);
 assert.equal(apply(fiveRunner,inverse(SPANS.r5)),stockRunner);
 assert.equal(apply(fiveWorker,inverse(SPANS.w5)),stockWorker);
 // Actual candidate is formed directly from original source fragments with
 // both sets of gates already composed. No second emit or patched five input.
 const runner=apply(stockRunner,SPANS.r6),worker=apply(stockWorker,SPANS.w6);
 assert.equal(apply(runner,inverse(SPANS.r6)),stockRunner);
 assert.equal(apply(worker,inverse(SPANS.w6)),stockWorker);
 const entry=PRELUDE+IMAGE_ONLY_IMPORTS+registry+support+runner+worker;
 assert.deepEqual(actual(entry),pins.single_six_entry);
 assert.equal((entry.match(/^export default \{async fetch/gm)||[]).length,1);
 assert.equal((entry.match(/^export async function researchCall\(/gm)||[]).length,1);
 assert(!entry.includes("const l1BuildRuntimeDigest = ")&&!entry.includes("node:")&&!entry.includes("LocalExactGzipDigestStream"));
 assert(!entry.includes("image26-python315-metered.wasm")&&!entry.includes("image26-profile-factory.mjs"),"no eager Image bundle");
 return Object.freeze({entry,originalPin:PIN_OLD.slice(),fiveComparisonPin:pins.five_comparison_entry.slice(),candidatePin:pins.single_six_entry.slice(),
  staticReverseToCanonicalSource:true,singleUnstampedWorkerEntry:true,providerBuildPerformed:false,guestStarts:0});
}
