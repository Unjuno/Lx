#!/usr/bin/env node
/* Offline common native-input identity preflight. No downloads, extraction,
 * compilation, linking, guest execution, or Site activation. This is not an
 * authorization or distribution gate. */
import {createHash} from 'node:crypto';
import {constants,openSync,closeSync,readSync,fstatSync,lstatSync,realpathSync} from 'node:fs';
import {resolve,dirname,join,isAbsolute} from 'node:path';
import {fileURLToPath} from 'node:url';
const SHA=/^[0-9a-f]{64}$/;
const ID=/^common-[0-9]{3}$/;
const leafName=/^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$/;
const MAX_MANIFEST=1024*1024;
const MAX_ROLE_BYTES=64*1024*1024;
const stamp=s=>[s.dev,s.ino,s.mode,s.nlink,s.size,s.mtimeNs,s.ctimeNs].map(String).join(':');
const dirId=s=>[s.dev,s.ino,s.mode].map(String).join(':');
const same=(a,b)=>stamp(a)===stamp(b);
function demand(ok,code){if(!ok)throw new Error(code);}
function record(x,keys){return x&&typeof x==='object'&&!Array.isArray(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));}
function safeRelative(name){
  return typeof name==='string'&&name.length>0&&name.length<=512&&!isAbsolute(name)&&
    !name.includes('\\')&&name.split('/').every(s=>leafName.test(s)&&s!=='.'&&s!=='..');
}
function realRoot(inputRoot){
  demand(typeof inputRoot==='string'&&inputRoot.length>0,'invalid_input_root');
  const p=resolve(inputRoot), s=lstatSync(p,{bigint:true});
  demand(s.isDirectory()&&!s.isSymbolicLink()&&realpathSync(p)===p,'root_not_real_directory');
  return {p,s};
}
function secureRead(root, relative, cap, observe){
  demand(safeRelative(relative),'invalid_relative_path');
  demand(Number.isSafeInteger(cap)&&cap>=0&&cap<=MAX_ROLE_BYTES,'invalid_read_cap');
  const names=relative.split('/'), parents=[];
  let p=root.p;
  demand(dirId(lstatSync(p,{bigint:true}))===dirId(root.s)&&realpathSync(p)===p,'root_changed');
  for(const name of names.slice(0,-1)){
    p=join(p,name);
    const s=lstatSync(p,{bigint:true});
    demand(s.isDirectory()&&!s.isSymbolicLink()&&realpathSync(p)===p,'unsafe_parent');
    parents.push([p,s]);
  }
  p=join(p,names.at(-1));
  const before=lstatSync(p,{bigint:true});
  demand(before.isFile()&&!before.isSymbolicLink()&&before.nlink===1n&&before.size>=0n&&
    before.size<=BigInt(cap)&&realpathSync(p)===p,'unsafe_or_oversize_leaf');
  const fd=openSync(p,constants.O_RDONLY|constants.O_NOFOLLOW|constants.O_NONBLOCK);
  try{
    demand(same(fstatSync(fd,{bigint:true}),before),'leaf_changed');
    const result=observe(fd,Number(before.size),before);
    demand(same(before,fstatSync(fd,{bigint:true}))&&same(before,lstatSync(p,{bigint:true}))&&
      realpathSync(p)===p,'leaf_changed');
    for(const [q,s] of parents)demand(same(s,lstatSync(q,{bigint:true}))&&realpathSync(q)===q,'parent_changed');
    demand(dirId(lstatSync(root.p,{bigint:true}))===dirId(root.s)&&realpathSync(root.p)===root.p,'root_changed');
    return result;
  }finally{closeSync(fd);}
}
function digest(fd,size){
  const sha=createHash('sha256'), b=Buffer.alloc(Math.min(65536,Math.max(1,size)));
  let off=0;
  while(off<size){
    const n=readSync(fd,b,0,Math.min(b.length,size-off),off);
    demand(n>0,'short_read'); sha.update(b.subarray(0,n)); off+=n;
  }
  demand(readSync(fd,b,0,1,size)===0,'length_changed');
  return sha.digest('hex');
}
function readManifest(root,relative){
  return secureRead(root,relative,MAX_MANIFEST,(fd,size)=>{
    const b=Buffer.alloc(size);let off=0;
    while(off<size){const n=readSync(fd,b,off,size-off,off);demand(n>0,'short_manifest');off+=n;}
    return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(b));
  });
}
export function validateContract(contract){
  demand(contract?.schema==='lx.common-native-recovery-contract/v1'&&Array.isArray(contract.roles)&&
    contract.roles.length>0&&contract.roles.length<=1000,'invalid_contract');
  const ids=new Set(),h5=new Set(),pymc=new Set();let bytes=0;
  for(const r of contract.roles){
    demand(record(r,['id','h5Ordinal','pymcOrdinal','bytes','sha256','historicalEvidence'])&&
      ID.test(r.id)&&Number.isInteger(r.h5Ordinal)&&r.h5Ordinal>=0&&r.h5Ordinal<482&&
      r.id==='common-'+String(r.h5Ordinal).padStart(3,'0')&&
      Number.isInteger(r.pymcOrdinal)&&r.pymcOrdinal>=0&&r.pymcOrdinal<609&&
      Number.isSafeInteger(r.bytes)&&r.bytes>0&&r.bytes<=MAX_ROLE_BYTES&&SHA.test(r.sha256)&&
      ['historically-measured-pin-now-matched','expected-pin-now-measured'].includes(r.historicalEvidence)&&
      !ids.has(r.id)&&!h5.has(r.h5Ordinal)&&!pymc.has(r.pymcOrdinal),'invalid_contract_role');
    ids.add(r.id);h5.add(r.h5Ordinal);pymc.add(r.pymcOrdinal);bytes+=r.bytes;
  }
  demand(contract.coverage?.sharedExactRoles===ids.size&&contract.coverage?.sharedExactBytes===bytes,'invalid_contract_counts');
  const gates=contract.gates;
  demand(gates?.historicalSolverArchiveIdentity===false&&gates.strictLinkReady===false&&gates.originalScienceVerified===false&&
    gates.siteReady===false&&gates.distributionAuthorized===false,'invalid_contract_gates');
  demand(Array.isArray(contract.blockedHistoricalSolverArchives)&&contract.blockedHistoricalSolverArchives.length===5&&
    contract.blockedHistoricalSolverArchives.every(x=>x.status==='historical-raw-not-recovered'&&
    Number.isSafeInteger(x.historicalExpectedBytes)&&x.historicalExpectedBytes>0&&SHA.test(x.historicalExpectedSha256)),
    'invalid_solver_boundary');
  return ids;
}
/** Verify caller-supplied material only. No report contains local filenames. */
export function verifyRecoveryInputs({contract,inputRoot,manifestRelative}){
  const ids=validateContract(contract),root=realRoot(inputRoot),manifest=readManifest(root,manifestRelative);
  demand(record(manifest,['schema','roles'])&&manifest.schema==='lx.native-recovery-inputs/v1'&&
    Array.isArray(manifest.roles)&&manifest.roles.length<=ids.size,'invalid_manifest');
  const selected=new Map(),paths=new Set();
  for(const x of manifest.roles){
    demand(record(x,['id','file'])&&ids.has(x.id)&&safeRelative(x.file)&&
      !selected.has(x.id)&&!paths.has(x.file)&&x.file!==manifestRelative,'invalid_or_duplicate_manifest_role');
    selected.set(x.id,x.file);paths.add(x.file);
  }
  const observed=[],missing=[],rejected=[],inodes=new Set();
  let verifiedBytes=0;
  for(const role of contract.roles){
    if(!selected.has(role.id)){missing.push(role.id);continue;}
    try{
      const result=secureRead(root,selected.get(role.id),role.bytes,(fd,size,s)=>{
        demand(size===role.bytes,'size_mismatch');
        const inode=s.dev.toString()+':'+s.ino.toString();
        demand(!inodes.has(inode),'duplicate_operand_inode');
        inodes.add(inode);
        demand(digest(fd,size)===role.sha256,'sha256_mismatch');
        return size;
      });
      observed.push(role.id);verifiedBytes+=result;
    }catch(e){
      // Only a fixed public reason code, never a local path or raw error string.
      const known=new Set(['sha256_mismatch','size_mismatch','duplicate_operand_inode','root_changed','unsafe_parent',
        'unsafe_or_oversize_leaf','leaf_changed','parent_changed','short_read','length_changed']);
      rejected.push({id:role.id,reason:known.has(e?.message)?e.message:'unreadable_or_invalid_leaf'});
    }
  }
  const status=rejected.length?'REJECTED':missing.length?'INCOMPLETE':'VERIFIED_SHARED_INPUTS';
  return {
    schema:'lx.native-recovery-preflight-result/v1',status,
    sharedInputIdentityVerified:status==='VERIFIED_SHARED_INPUTS',
    expectedRoles:contract.roles.length,verifiedRoles:observed.length,verifiedBytes,
    verifiedRoleIds:observed,missingRoleIds:missing,rejected,
    missingHistoricalSolverArchives:contract.blockedHistoricalSolverArchives.map(x=>x.id),
    historicalSolverArchiveIdentity:false,strictLinkReady:false,originalScienceVerified:false,siteReady:false,distributionAuthorized:false
  };
}
function cli(){
  const args=process.argv.slice(2);
  demand(args.length===4&&args[0]==='--input-root'&&args[2]==='--manifest','usage');
  const contractRoot=realRoot(dirname(dirname(fileURLToPath(import.meta.url))));
  const contract=readManifest(contractRoot,'recovery/common-runtime-contract.json');
  const result=verifyRecoveryInputs({contract,inputRoot:args[1],manifestRelative:args[3]});
  console.log(JSON.stringify(result));
  process.exitCode=result.status==='VERIFIED_SHARED_INPUTS'?0:result.status==='INCOMPLETE'?2:1;
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  try{cli();}catch{
    // Invalid inputs can contain local names; do not expose them in the CLI.
    console.log(JSON.stringify({schema:'lx.native-recovery-preflight-result/v1',status:'INVALID_INPUT',
      sharedInputIdentityVerified:false,strictLinkReady:false,originalScienceVerified:false,siteReady:false,distributionAuthorized:false}));
    process.exitCode=1;
  }
}
