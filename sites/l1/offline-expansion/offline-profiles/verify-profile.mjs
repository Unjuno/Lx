// Offline identity verification only. Never imports or executes a candidate.
import {createHash} from 'node:crypto';
import {closeSync, constants, fstatSync, openSync, readFileSync, readSync} from 'node:fs';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';

const sha=b=>createHash('sha256').update(b).digest('hex');
const bound=64*1024*1024;
const small=1024*1024;
const hashPattern=/^[0-9a-f]{64}$/;
const manifestPin='cb9a60b4858a23bcbe9cc3e1d4cf18de3d10082ff12e58e5392730f4b1c5272b';
const fileRoles=['wasm','python_zip','runner','shim_directory','source'];
const handoffRoles=['dataset','producer_receipt','consumer_receipt'];
const idPattern=/^[a-z][a-z0-9-]{1,63}$/;
const shimNames=['dist/debug.js','dist/fd.js','dist/fs_mem.js','dist/fs_opfs.js',
 'dist/index.js','dist/strace.js','dist/wasi.js','dist/wasi_defs.js','package.json'];

class Refusal extends Error {
 constructor(code, role) { super(code); this.code=code; if(role)this.role=role; }
}
const refuse=(code, role)=>{throw new Refusal(code,role);};
function deepFreeze(x) {
 if(x && typeof x==='object') {
  for(const v of Object.values(x))deepFreeze(v);
  Object.freeze(x);
 }
 return x;
}
let registry;
function registered() {
 if(registry)return registry;
 const raw=readFileSync(new URL('./profiles.json',import.meta.url));
 if(raw.length>64*1024||sha(raw)!==manifestPin)refuse('manifest_identity_mismatch');
 try {
  const m=JSON.parse(raw);
  if(m.schema_version!==2||m.scope!=='offline_known_fixture_only'||
    !/^[0-9a-f]{40}$/.test(m.evidence_commit)||
    Object.keys(m.shim_sha256).sort().join()!==shimNames.join()||
    !Object.values(m.shim_sha256).every(d=>hashPattern.test(d)))refuse('manifest_invalid');
  const ids=new Set();
  for(const p of m.profiles) {
   if(ids.has(p.id)||! /^[A-Z]$/.test(p.id))refuse('manifest_invalid');
   ids.add(p.id);
   for(const pp of [p.artifacts.wasm,p.artifacts.python_zip]) {
    if(!hashPattern.test(pp.sha256)||!Number.isInteger(pp.bytes)||pp.bytes<1||pp.bytes>bound)
     refuse('manifest_invalid');
   }
   if(!hashPattern.test(p.artifacts.runner.sha256))refuse('manifest_invalid');
  }
  const names=new Set();
  for(const w of m.workloads) {
   if(names.has(w.id)||!/^[a-z][a-z0-9-]{1,63}$/.test(w.id)||!ids.has(w.profile_id)||
      !hashPattern.test(w.source_sha256)||!hashPattern.test(w.receipt_sha256)||
      w.acceptance!=='local_wasi_terminal_pass'||typeof w.one_guest_combined!=='boolean'||
      !w.receipt_path.startsWith('sites/l1/offline-expansion/')||
      (w.receipt_commit!==undefined&&!/^[0-9a-f]{40}$/.test(w.receipt_commit)))refuse('manifest_invalid');
   names.add(w.id);
  }
  const handoffIds=new Set(),consumers=new Set();
  for(const h of m.handoffs) {
   const producer=m.workloads.find(w=>w.id===h.producer_workload_id);
   const consumer=m.workloads.find(w=>w.id===h.consumer_workload_id);
   if(!idPattern.test(h.id)||handoffIds.has(h.id)||consumers.has(h.consumer_workload_id)||
      !producer||!consumer||producer.profile_id===consumer.profile_id||
      consumer.handoff_id!==h.id||producer.handoff_id!==undefined||
      !hashPattern.test(h.dataset.sha256)||!Number.isInteger(h.dataset.bytes)||
      h.dataset.bytes<1||h.dataset.bytes>262144||
      h.mount.path!=='/work/dataset.bin'||h.mount.read_only!==true||
      h.producer_replayed!==false||h.hosted_transfer!==false)
    refuse('manifest_invalid');
   handoffIds.add(h.id);
   consumers.add(h.consumer_workload_id);
  }
  if(m.workloads.some(w=>w.handoff_id!==undefined&&!consumers.has(w.id)))refuse('manifest_invalid');
  registry=deepFreeze(m);
  return registry;
 }catch(error) {
  if(error instanceof Refusal)throw error;
  refuse('manifest_invalid');
 }
}

export function inspectProfile(workload) {
 if(typeof workload!=='string'||!/^[a-z][a-z0-9-]{1,63}$/.test(workload))
  refuse('unsupported_workload');
 const m=registered(),w=m.workloads.find(item=>item.id===workload);
 if(!w)refuse('unsupported_workload');
 return Object.freeze({scope:m.scope,evidence_commit:w.receipt_commit??m.evidence_commit,workload:w,
  profile:m.profiles.find(p=>p.id===w.profile_id),guest_execution:false});
}

export function inspectHandoff(id) {
 if(typeof id!=='string'||!idPattern.test(id))refuse('unsupported_handoff');
 const h=registered().handoffs.find(x=>x.id===id);
 if(!h)refuse('unsupported_handoff');
 return Object.freeze({scope:'offline_saved_artifact_handoff_only',handoff:h,
  producer:inspectProfile(h.producer_workload_id),consumer:inspectProfile(h.consumer_workload_id),
  guest_execution:false});
}

export function verifyArtifact(role, filename, pin) {
 const max=pin?.max_bytes??bound;
 if(typeof filename!=='string'||filename.length===0||filename.includes('\0')||
    !hashPattern.test(pin?.sha256)||!Number.isInteger(max)||max<1||max>bound||
    (pin.bytes!==undefined&&(!Number.isInteger(pin.bytes)||pin.bytes<1||pin.bytes>max)))
  refuse('invalid_artifact_set',role);
 if(!constants.O_NOFOLLOW||!constants.O_NONBLOCK)refuse('unsupported_platform');
 let fd;
 try {fd=openSync(filename,constants.O_RDONLY|constants.O_NONBLOCK|constants.O_NOFOLLOW);}
 catch {refuse('artifact_unreadable',role);}
 try {
  const start=fstatSync(fd,{bigint:true});
  if(!start.isFile())refuse('artifact_not_regular',role);
  if(start.size<1n||start.size>BigInt(max)||
     (pin.bytes!==undefined&&start.size!==BigInt(pin.bytes)))
   refuse('artifact_size_mismatch',role);
  const hash=createHash('sha256'),scratch=Buffer.allocUnsafe(64*1024);
  let total=0;
  for(;;) {
   const n=readSync(fd,scratch,0,scratch.length,null);
   if(n===0)break;
   total+=n;
   if(total>max||BigInt(total)>start.size)refuse('artifact_changed',role);
   hash.update(scratch.subarray(0,n));
  }
  const end=fstatSync(fd,{bigint:true});
  if(BigInt(total)!==start.size||end.size!==start.size||
    end.ctimeNs!==start.ctimeNs||end.mtimeNs!==start.mtimeNs)refuse('artifact_changed',role);
  const observed=hash.digest('hex');
  if(observed!==pin.sha256)refuse('artifact_hash_mismatch',role);
  return {bytes:total,sha256:observed};
 } catch(error) {
  if(error instanceof Refusal)throw error;
  refuse('artifact_unreadable',role);
 } finally {
  closeSync(fd);
 }
}

function requirePaths(filenames,roles) {
 if(!filenames||typeof filenames!=='object'||
    ![Object.prototype,null].includes(Object.getPrototypeOf(filenames))||
    Reflect.ownKeys(filenames).length!==roles.length)refuse('invalid_artifact_set');
 const paths=Object.create(null);
 for(const role of roles) {
  const d=Object.getOwnPropertyDescriptor(filenames,role);
  if(!d||typeof d.value!=='string'||!d.value.length||d.value.includes('\0'))
   refuse('invalid_artifact_set',role);
  paths[role]=d.value;
 }
 return paths;
}

export function verifySavedHandoff(id,filenames) {
 const selected=inspectHandoff(id),paths=requirePaths(filenames,handoffRoles);
 const h=selected.handoff;
 const dataset=verifyArtifact('dataset',paths.dataset,{...h.dataset,max_bytes:262144});
 const producer=verifyArtifact('producer_receipt',paths.producer_receipt,
  {sha256:selected.producer.workload.receipt_sha256,max_bytes:small});
 const consumer=verifyArtifact('consumer_receipt',paths.consumer_receipt,
  {sha256:selected.consumer.workload.receipt_sha256,max_bytes:small});
 return {status:'verified_saved_handoff_identities_only',handoff_id:id,
  producer_workload:h.producer_workload_id,consumer_workload:h.consumer_workload_id,
  dataset,producer_receipt:producer,consumer_receipt:consumer,mount:h.mount,
  guest_execution:false,hosted_transfer:false};
}

export function verifyOfflineProfile(workload, filenames) {
 const selected=inspectProfile(workload);
 const h=selected.workload.handoff_id===undefined?null:inspectHandoff(selected.workload.handoff_id).handoff;
 const paths=requirePaths(filenames,h?[...fileRoles,'dataset']:fileRoles);
 const p=selected.profile.artifacts,w=selected.workload, checked={};
 checked.wasm=verifyArtifact('wasm',paths.wasm,p.wasm);
 checked.python_zip=verifyArtifact('python_zip',paths.python_zip,p.python_zip);
 checked.runner=verifyArtifact('runner',paths.runner,{...p.runner,max_bytes:small});
 checked.source=verifyArtifact('source',paths.source,{sha256:w.source_sha256,max_bytes:small});
 checked.shim={};
 for(const name of shimNames) {
  checked.shim[name]=verifyArtifact('shim/'+name,join(paths.shim_directory,name),
    {sha256:registered().shim_sha256[name],max_bytes:small});
 }
 if(h)checked.dataset=verifyArtifact('dataset',paths.dataset,{...h.dataset,max_bytes:262144});
 return {status:'verified_artifact_identities_only',guest_execution:false,
  workload:w.id,profile:selected.profile.id,evidence_commit:selected.evidence_commit,
  receipt:{path:w.receipt_path,sha256:w.receipt_sha256},artifact_identities:checked};
}

function cli(args) {
 if(args.length===1&&args[0]==='list') {
  const r=registered();
  return {scope:r.scope,evidence_commit:r.evidence_commit,guest_execution:false,
   workloads:r.workloads.map(w=>({id:w.id,profile:w.profile_id})),
   handoffs:r.handoffs.map(h=>h.id),unsupported:r.unsupported};
 }
 if(args.length===2&&args[0]==='describe')return inspectProfile(args[1]);
 if(args.length===2&&args[0]==='describe-handoff')return inspectHandoff(args[1]);
 if(args.length===5&&args[0]==='verify-handoff')
  return verifySavedHandoff(args[1],Object.fromEntries(handoffRoles.map((x,i)=>[x,args[i+2]])));
 if((args.length===7||args.length===8)&&args[0]==='verify') {
  const roles=args.length===8?[...fileRoles,'dataset']:fileRoles;
  return verifyOfflineProfile(args[1],Object.fromEntries(roles.map((x,i)=>[x,args[i+2]])));
 }
 refuse('invalid_arguments');
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url) {
 try {process.stdout.write(JSON.stringify(cli(process.argv.slice(2)))+'\n');}
 catch(error) {
  process.stderr.write(JSON.stringify({error:error instanceof Refusal?error.code:'preflight_failed',
   ...(error instanceof Refusal&&error.role?{role:error.role}:{}),guest_execution:false})+'\n');
  process.exitCode=2;
 }
}
