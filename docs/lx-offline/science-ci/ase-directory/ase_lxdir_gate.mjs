// A fixture-only entrance for local LX CI; not linked into the standard Worker.
import {createHash} from 'node:crypto';

const digest = data => createHash('sha256').update(data).digest('hex');
export const directoryPin = Object.freeze([1_008_949, '075c7081831df5d277256baaf96b4238c9b95c5aa845d38b5ca53a908d35b216']);
export const projectPin = Object.freeze([1472, 'fca40891063f4dac3b9c034a51f3c67fc444b9e6c1c0260783ddf55fbd570503']);
const bootstrapPin = '7740133212378ffc2433eb6a2f1c519df77b9b8e71aaf61773cd947a7fa11e80';
const limit = 2 * 1024 * 1024, headerLimit = 64 * 1024, fileLimit = 1024 * 1024;
const family = /^ase\/(?:[A-Za-z0-9_.-]+\/)*[A-Za-z0-9_.-]+\.py$/;
const metadata = /^ase-3\.25\.0\.dist-info\/(?:METADATA|WHEEL|licenses\/(?:COPYING|COPYING\.LESSER|LICENSE)\.txt)$/;
const keyShape = (value, fields) => value && !Array.isArray(value) &&
 typeof value === 'object' && Object.keys(value).length === fields.length &&
 fields.every(field=>Object.hasOwn(value,field));

function fileBytes(value, [size, hash]) {
 if (!(value instanceof Uint8Array) || value.byteLength !== size) return false;
 return digest(value) === hash;
}
function invalid() { throw new Error('invalid_ase_directory_snapshot'); }

export function parseAseDirectory(raw) {
 if (!(raw instanceof Uint8Array) || raw.length < 13 || raw.length > limit) invalid();
 const bytes=Buffer.from(raw);
 if (!bytes.subarray(0,8).equals(Buffer.from('LXDIR001','ascii'))) invalid();
 const headLen=bytes.readUInt32BE(8), start=12+headLen;
 if (!headLen || headLen>headerLimit || start>bytes.length) invalid();
 const header=bytes.subarray(12,start);
 if (header.some(x=>x>127)) invalid();
 let doc;
 try { doc=JSON.parse(header.toString('ascii')); } catch { invalid(); }
 if (!keyShape(doc,['schema','files']) || doc.schema!=='lx.directory/v1' ||
     !Array.isArray(doc.files) || !doc.files.length || doc.files.length>256) invalid();
 // Require the original canonical encoder, not a JSON interpretation with
 // duplicate keys, alternate number spellings, or ignored fields.
 if (!Buffer.from(JSON.stringify(doc),'ascii').equals(header)) invalid();
 const trie=new Map();
 let cursor=start, last='', nodes=0;
 for (const row of doc.files) {
  if (!keyShape(row,['path','bytes']) || Object.keys(row).join(',')!=='path,bytes') invalid();
  const name=row.path,count=row.bytes;
  if (typeof name!=='string' || name<=last || name.length>240 ||
      !(family.test(name)||metadata.test(name)) || !/^[A-Za-z0-9_.\/-]+$/.test(name) ||
      !Number.isSafeInteger(count) || count<0 || count>fileLimit || cursor+count>bytes.length) invalid();
  const segments=name.split('/');
  if (segments.length>12 || segments.some(part=>part==='.'||part==='..')) invalid();
  let here=trie;
  for (const dir of segments.slice(0,-1)) {
   if (!here.has(dir)) { here.set(dir,new Map()); nodes++; }
   const child=here.get(dir);
   if (!(child instanceof Map)) invalid();
   here=child;
  }
  const leaf=segments.at(-1);
  if (here.has(leaf) || ++nodes>1024) invalid();
  here.set(leaf,bytes.subarray(cursor,cursor+count));
  cursor+=count;last=name;
 }
 if (Object.keys(doc).join(',')!=='schema,files' || cursor!==bytes.length) invalid();
 return {tree:trie,count:doc.files.length};
}

export function admitAseSnapshot(code, options) {
 const {fuel,workspaceFiles,datasetBytes,projectFiles,dependencyFiles,dependencyBootstrap,
        artifact,aseCiDirectoryBytes}=options;
 if (typeof code!=='string' || Buffer.byteLength(code)!==905 || digest(code)!==bootstrapPin ||
     fuel!==650_000_000 || workspaceFiles!==undefined || datasetBytes!==undefined ||
     dependencyFiles!==undefined || dependencyBootstrap!==undefined || artifact!==undefined ||
     !Array.isArray(projectFiles) || projectFiles.length!==1 ||
     !keyShape(projectFiles[0],['name','data']) || projectFiles[0].name!=='project.zip' ||
     !fileBytes(projectFiles[0].data,projectPin) || !fileBytes(aseCiDirectoryBytes,directoryPin))
  throw new Error('unapproved_ase_ci_fixture');
 const {tree,count}=parseAseDirectory(aseCiDirectoryBytes);
 if (count!==76 || !tree.get('ase')?.has('__init__.py')) invalid();
 return tree;
}


// Scoped to this fixed-preview1 local mount. In pinned SDK34 libc, openat
// masks the requested mode with the inherited fdstat rights. The shim default
// zero masks all access intent. Keep only legitimate read rights plus a marker
// (DATASYNC) rejected before opening; never advertise or forward FD_WRITE.
export function bindAseReadOnlyDirectory(root,OpenDirectory,w) {
 if (!(root instanceof OpenDirectory)) throw new Error('invalid_ase_read_only_root');
 const readRights=BigInt(w.RIGHTS_FD_READ|w.RIGHTS_FD_READDIR|w.RIGHTS_FD_SEEK|w.RIGHTS_FD_TELL|
                         w.RIGHTS_FD_FILESTAT_GET|w.RIGHTS_PATH_OPEN|w.RIGHTS_PATH_FILESTAT_GET);
 const dirRights=BigInt(w.RIGHTS_FD_READDIR|w.RIGHTS_FD_FILESTAT_GET|
                        w.RIGHTS_PATH_OPEN|w.RIGHTS_PATH_FILESTAT_GET);
 const marker=BigInt(w.RIGHTS_FD_DATASYNC);
 const seen=new WeakSet();
 const deny=()=>w.ERRNO_NOTCAPABLE;
 const denyOpen=()=>({ret:deny(),fd_obj:null});
 const denyWrite=()=>({ret:deny(),nwritten:0});
 function lockMutations(fd) {
  for(const name of ['fd_allocate','fd_sync','fd_datasync','fd_fdstat_set_flags','fd_filestat_set_size',
    'fd_filestat_set_times','path_create_directory','path_filestat_set_times','path_link',
    'path_remove_directory','path_unlink_file','path_symlink'])fd[name]=deny;
  fd.fd_write=denyWrite;
  fd.fd_pwrite=denyWrite;
  fd.path_unlink=()=>({ret:deny(),inode_obj:null});
 }
 function bind(dir) {
  if(seen.has(dir))return dir;
  seen.add(dir);
  const stat=dir.fd_fdstat_get.bind(dir),open=dir.path_open.bind(dir);
  lockMutations(dir);
  dir.fd_fdstat_get=()=>{
   const r=stat();
   if(r.ret===0 && r.fdstat) {
    r.fdstat.fs_rights_base=dirRights;
    // Intent metadata only. A request carrying the marker is denied below.
    r.fdstat.fs_rights_inherited=readRights|marker;
   }
   return r;
  };
  dir.path_open=(flags,file,oflags,base,inherited,fdflags)=>{
   if((oflags&~w.OFLAGS_DIRECTORY)!==0 || (fdflags&~w.FDFLAGS_NONBLOCK)!==0 ||
      (base&~readRights)!==0n)return denyOpen();
   const result=open(flags,file,oflags,base,inherited&readRights,fdflags);
   if(result.ret!==0)return result;
   const fd=result.fd_obj;
   if(fd instanceof OpenDirectory)bind(fd);
   else if(fd?.file?.readonly===true)lockMutations(fd);
   else return denyOpen();
   return result;
  };
  return dir;
 }
 return bind(root);
}

// No guest here. Check normal permissions with the exact already verified
// preview1 shim injected into CI, including the child fd propagation.
export function checkAseReadOnlyShim({File,Directory,PreopenDirectory,OpenDirectory,wasi:w}) {
 const leaf=new File(new Uint8Array([17,23]),{readonly:true});
 const root=bindAseReadOnlyDirectory(new PreopenDirectory('/lx-proof',[
  ['child',new Directory([['fixed.py',leaf]])],
 ]),OpenDirectory,w);
 const rights=BigInt(w.RIGHTS_FD_READ|w.RIGHTS_FD_READDIR);
 const inherited=root.fd_fdstat_get().fdstat.fs_rights_inherited;
 const child=root.path_open(0,'child',w.OFLAGS_DIRECTORY,rights,inherited,0).fd_obj;
 if(!(child instanceof OpenDirectory))throw new Error('ase_read_only_directory_preflight');
 const stat=child.fd_fdstat_get().fdstat.fs_rights_inherited;
 const data=child.path_open(0,'fixed.py',0,rights,stat,0).fd_obj;
 const r=data?.fd_read(2);
 const denied=w.ERRNO_NOTCAPABLE;
 if(!r || r.ret!==0 || r.data.length!==2 || r.data[0]!==17 || r.data[1]!==23 ||
    (stat&BigInt(w.RIGHTS_FD_WRITE))!==0n ||
    child.path_open(0,'fixed.py',0,BigInt(w.RIGHTS_FD_DATASYNC),stat,0).ret!==denied ||
    data.fd_write(new Uint8Array(0)).ret!==denied || data.fd_filestat_set_size(2n)!==denied ||
    child.path_create_directory('unused')!==denied)
  throw new Error('ase_read_only_permission_preflight');
}
