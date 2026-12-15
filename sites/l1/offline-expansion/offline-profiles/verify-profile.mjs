// Offline identity verification only. Never imports or executes a candidate.
import {createHash} from 'node:crypto';
import {closeSync, constants, fstatSync, openSync, readFileSync, readSync} from 'node:fs';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';

const sha=b=>createHash('sha256').update(b).digest('hex');
const bound=64*1024*1024;
const small=1024*1024;
const hashPattern=/^[0-9a-f]{64}$/;
const manifestPin='f3104dee193ad9470c00359580c3a8510181143dd64b519cef592979604153a7';
const fileRoles=['wasm','python_zip','runner','shim_directory','source'];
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
  if(m.schema_version!==1||m.scope!=='offline_known_fixture_only'||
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
      !w.receipt_path.startsWith('sites/l1/offline-expansion/'))refuse('manifest_invalid');
   names.add(w.id);
  }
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
 return Object.freeze({scope:m.scope,evidence_commit:m.evidence_commit,workload:w,
  profile:m.profiles.find(p=>p.id===w.profile_id),guest_execution:false});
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

export function verifyOfflineProfile(workload, filenames) {
 const selected=inspectProfile(workload);
 if(!filenames||typeof filenames!=='object'||
    ![Object.prototype,null].includes(Object.getPrototypeOf(filenames))||
    Reflect.ownKeys(filenames).length!==fileRoles.length)refuse('invalid_artifact_set');
 const paths=Object.create(null);
 for(const role of fileRoles) {
  const d=Object.getOwnPropertyDescriptor(filenames,role);
  if(!d||typeof d.value!=='string'||!d.value.length||d.value.includes('\0'))
   refuse('invalid_artifact_set',role);
  paths[role]=d.value;
 }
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
 return {status:'verified_artifact_identities_only',guest_execution:false,
  workload:w.id,profile:selected.profile.id,evidence_commit:selected.evidence_commit,
  receipt:{path:w.receipt_path,sha256:w.receipt_sha256},artifact_identities:checked};
}

function cli(args) {
 if(args.length===1&&args[0]==='list') {
  const r=registered();
  return {scope:r.scope,evidence_commit:r.evidence_commit,guest_execution:false,
   workloads:r.workloads.map(w=>({id:w.id,profile:w.profile_id})),unsupported:r.unsupported};
 }
 if(args.length===2&&args[0]==='describe')return inspectProfile(args[1]);
 if(args.length===7&&args[0]==='verify')
  return verifyOfflineProfile(args[1],Object.fromEntries(fileRoles.map((x,i)=>[x,args[i+2]])));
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
