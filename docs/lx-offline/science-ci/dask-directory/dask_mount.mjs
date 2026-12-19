// Standalone fixed Dask CI inputs. This file is not a Site/Worker dependency.
import {createHash} from 'node:crypto';

const hash=b=>createHash('sha256').update(b).digest('hex');
export const capsuleSchema='lx.dask-fixed-ci/v1';
export const bootPin=Object.freeze([996,'1998e4a4659a888128ed1d4022f7b219b1089da9a46878002cb69611c4d99fc1']);
export const mediaPins=Object.freeze({
 project:Object.freeze([769,'71d785bbcb83d698a56b9b8e7fb2853d704af8e25df454c57b54a37950688d55']),
 directory:Object.freeze([1953254,'65caef52738e6bae38406b6b68e7629d84ba5cb97ffbe8f6d9ed82fa1c42e1a0']),
 dependencyA:Object.freeze([256838,'a642b4cc79b7265014555c963ad11a404378dac32a274db0e1c134c18fff71d0']),
 dependencyB:Object.freeze([256168,'bb419ca856b196202df94e4f6a8f6596150aaf5b012eeec4a8f710de18e60b73']),
});

const regularPath=/^[A-Za-z0-9_.-]+(?:\/[A-Za-z0-9_.-]+)*$/;
const members=/^(?:dask|toolz|tlz|yaml)\//;
const dist=/^(?:dask-2025\.5\.1|toolz-1\.2\.0|pyyaml-6\.0\.4)\.dist-info\/(?:METADATA|WHEEL)$/i;
const suffix=/\.(?:py|txt|json|csv|npy|npz|rst|md|toml|yaml|yml|ini|cfg|xml|html|css|svg|png|jpg|jpeg|pyi|typed|dat|tsv)$/;
function shape(x,names){
 return x && typeof x==='object' && !Array.isArray(x) &&
  Object.keys(x).length===names.length && names.every(k=>Object.hasOwn(x,k));
}
function pin(bytes,[size,sha]){
 return bytes instanceof Uint8Array && bytes.byteLength===size && hash(bytes)===sha;
}
function invalid(){throw new Error('invalid_dask_lxdir_snapshot');}

export function parseDaskDirectory(raw){
 if(!(raw instanceof Uint8Array)||raw.length<13||raw.length>2*1024*1024)invalid();
 const bytes=Buffer.from(raw);
 if(!bytes.subarray(0,8).equals(Buffer.from('LXDIR001')))invalid();
 const length=bytes.readUInt32BE(8), start=12+length;
 if(length<1 || length>65_536 || start>bytes.length)invalid();
 const hdr=bytes.subarray(12,start);
 if(hdr.some(x=>x>127))invalid();
 let manifest;
 try{manifest=JSON.parse(hdr.toString('ascii'));}catch{invalid();}
 if(!shape(manifest,['schema','files']) || Object.keys(manifest).join(',')!=='schema,files' ||
    manifest.schema!=='lx.directory/v1' || !Array.isArray(manifest.files) ||
    !manifest.files.length || manifest.files.length>256 ||
    !Buffer.from(JSON.stringify(manifest),'ascii').equals(hdr))invalid();
 const tree=new Map();
 let last='', at=start,nodes=0;
 for(const row of manifest.files){
  if(!shape(row,['path','bytes']) || Object.keys(row).join(',')!=='path,bytes')invalid();
  const p=row.path,n=row.bytes;
  if(typeof p!=='string'||p<=last||p.length>240||!regularPath.test(p)||
     !(dist.test(p)||(members.test(p)&&suffix.test(p)))||
     !Number.isSafeInteger(n)||n<0||n>1024*1024||at+n>bytes.length)invalid();
  const parts=p.split('/');
  if(parts.length>12||parts.some(s=>s==='.'||s==='..'))invalid();
  let dir=tree;
  for(const component of parts.slice(0,-1)){
   if(!dir.has(component)){dir.set(component,new Map());nodes++;}
   dir=dir.get(component);
   if(!(dir instanceof Map))invalid();
  }
  const leaf=parts.at(-1);
  if(dir.has(leaf)||++nodes>1024)invalid();
  dir.set(leaf,bytes.subarray(at,at+n));
  last=p;at+=n;
 }
 if(at!==bytes.length)invalid();
 return {tree,count:manifest.files.length};
}

export function admitDaskSnapshot(code,options){
 const {fuel,workspaceFiles,datasetBytes,projectFiles,dependencyFiles,dependencyBootstrap,
        artifact,daskFixture}=options;
 if(typeof code!=='string'||!pin(Buffer.from(code),bootPin)||fuel!==650_000_000||
    workspaceFiles!==undefined||datasetBytes!==undefined||projectFiles!==undefined||
    dependencyFiles!==undefined||dependencyBootstrap!==undefined||artifact!==undefined||
    !shape(daskFixture,['schema',...Object.keys(mediaPins)])||daskFixture.schema!==capsuleSchema||
    !Object.entries(mediaPins).every(([key,expected])=>pin(daskFixture[key],expected)))
  throw new Error('unapproved_dask_ci_fixture');
 const {tree,count}=parseDaskDirectory(daskFixture.directory);
 if(count!==145||!tree.get('dask')?.get('dask.yaml')?.length)invalid();
 return {tree,files:[['project.zip',Buffer.from(daskFixture.project)],
  ['dependency-0.zip',Buffer.from(daskFixture.dependencyA)],
  ['dependency-1.zip',Buffer.from(daskFixture.dependencyB)]]};
}

export function protectDaskMount(handle,OpenDirectory,w){
 if(!(handle instanceof OpenDirectory))throw new Error('invalid_dask_read_only_mount');
 // A fixed preview1 libc needs a write-intent marker in the inherited
 // metadata (not write authority). The guard rejects it before delegation.
 const readable=BigInt(w.RIGHTS_FD_READ|w.RIGHTS_FD_READDIR|w.RIGHTS_FD_SEEK|w.RIGHTS_FD_TELL|
                       w.RIGHTS_FD_FILESTAT_GET|w.RIGHTS_PATH_OPEN|w.RIGHTS_PATH_FILESTAT_GET);
 const onDir=BigInt(w.RIGHTS_FD_READDIR|w.RIGHTS_FD_FILESTAT_GET|w.RIGHTS_PATH_OPEN|w.RIGHTS_PATH_FILESTAT_GET);
 const marker=BigInt(w.RIGHTS_FD_DATASYNC);
 const denied=w.ERRNO_NOTCAPABLE;
 const seen=new WeakSet();
 function lock(fd){
  for(const method of ['fd_allocate','fd_sync','fd_datasync','fd_fdstat_set_flags','fd_filestat_set_size',
   'fd_filestat_set_times','path_create_directory','path_filestat_set_times','path_link',
   'path_remove_directory','path_unlink_file','path_symlink'])fd[method]=()=>denied;
  fd.fd_write=fd.fd_pwrite=()=>({ret:denied,nwritten:0});
  fd.path_unlink=()=>({ret:denied,inode_obj:null});
 }
 function bind(dir){
  if(seen.has(dir))return dir;
  seen.add(dir);
  const stat=dir.fd_fdstat_get.bind(dir),open=dir.path_open.bind(dir);
  lock(dir);
  dir.fd_fdstat_get=()=>{
   const r=stat();
   if(r.ret===0&&r.fdstat){r.fdstat.fs_rights_base=onDir;r.fdstat.fs_rights_inherited=readable|marker;}
   return r;
  };
  dir.path_open=(flags,p,oflags,base,inherit,fdflags)=>{
   if((oflags&~w.OFLAGS_DIRECTORY)!==0||(fdflags&~w.FDFLAGS_NONBLOCK)!==0||(base&~readable)!==0n)
    return {ret:denied,fd_obj:null};
   const r=open(flags,p,oflags,base,inherit&readable,fdflags);
   if(r.ret!==0)return r;
   if(r.fd_obj instanceof OpenDirectory)bind(r.fd_obj);
   else if(r.fd_obj?.file?.readonly===true)lock(r.fd_obj);
   else return {ret:denied,fd_obj:null};
   return r;
  };
  return dir;
 }
 return bind(handle);
}

export function checkDaskShim({Directory,PreopenDirectory,OpenDirectory,File,wasi:w}){
 const inode=new File(new Uint8Array([11,13]),{readonly:true});
 const top=protectDaskMount(new PreopenDirectory('/lx-dask-test',[
  ['model',new Directory([['x.py',inode]])],
 ]),OpenDirectory,w);
 const readBits=BigInt(w.RIGHTS_FD_READ|w.RIGHTS_FD_READDIR);
 const inherit=top.fd_fdstat_get().fdstat.fs_rights_inherited;
 const sub=top.path_open(0,'model',w.OFLAGS_DIRECTORY,readBits,inherit,0).fd_obj;
 if(!(sub instanceof OpenDirectory))throw new Error('dask_read_only_shim_directory');
 const s=sub.fd_fdstat_get().fdstat.fs_rights_inherited;
 const fd=sub.path_open(0,'x.py',0,readBits,s,0).fd_obj;
 const bytes=fd?.fd_read(2)?.data;
 if(!bytes||bytes.length!==2||bytes[0]!==11||bytes[1]!==13||
    (s&BigInt(w.RIGHTS_FD_WRITE))!==0n||
    sub.path_open(0,'x.py',0,BigInt(w.RIGHTS_FD_DATASYNC),s,0).ret!==w.ERRNO_NOTCAPABLE||
    fd.fd_filestat_set_size(2n)!==w.ERRNO_NOTCAPABLE||
    fd.fd_write(new Uint8Array(0)).ret!==w.ERRNO_NOTCAPABLE)
  throw new Error('dask_read_only_shim_preflight');
}
