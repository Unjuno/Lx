import assert from 'node:assert/strict';
import {test} from 'node:test';
import * as policy from './ase_lxdir_gate.mjs';

// WASI preview1 fields used by the fixed SDK's openat and browser_wasi_shim.
const defs={RIGHTS_FD_DATASYNC:1,RIGHTS_FD_READ:2,RIGHTS_FD_SEEK:4,RIGHTS_FD_TELL:32,
 RIGHTS_FD_WRITE:64,RIGHTS_PATH_OPEN:8192,RIGHTS_FD_READDIR:16384,
 RIGHTS_PATH_FILESTAT_GET:262144,RIGHTS_FD_FILESTAT_GET:2097152,
 OFLAGS_DIRECTORY:2,OFLAGS_CREAT:1,OFLAGS_TRUNC:8,FDFLAGS_APPEND:1,FDFLAGS_NONBLOCK:4,
 ERRNO_NOTCAPABLE:76};
class DirectoryFd {
 constructor(child=null){this.child=child;this.opens=[];}
 fd_fdstat_get(){return {ret:0,fdstat:{fs_rights_base:0n,fs_rights_inherited:0n}};}
 path_open(a,p,c,d,e,f){this.opens.push([a,p,c,d,e,f]);return {ret:0,fd_obj:this.child??{file:{readonly:true}}};}
}
const mount=(d)=>policy.bindAseReadOnlyDirectory(d,DirectoryFd,defs);
function get(r,mode) {
 const inherit=r.fd_fdstat_get().fdstat.fs_rights_inherited;
 let expected=BigInt(defs.RIGHTS_FD_FILESTAT_GET|defs.RIGHTS_FD_SEEK|defs.RIGHTS_FD_TELL);
 if(mode==='read'||mode==='read-write') expected|=BigInt(defs.RIGHTS_FD_READ);
 if(mode==='write'||mode==='read-write') expected|=BigInt(defs.RIGHTS_FD_WRITE|defs.RIGHTS_FD_DATASYNC);
 return {base:expected&inherit,inherit};
}
test('new fixed mount propagates write intent to denial without granting write',()=>{
 assert.equal(typeof policy.bindAseReadOnlyDirectory,'function','descriptor guard not yet installed');
 const fd=mount(new DirectoryFd());
 const bits=fd.fd_fdstat_get().fdstat.fs_rights_inherited;
 assert.equal(bits & BigInt(defs.RIGHTS_FD_WRITE),0n);
 for(const mode of ['write','read-write']){
  const {base,inherit}=get(fd,mode);
  assert.equal(fd.path_open(1,'ase/__init__.py',0,base,inherit,0).ret,defs.ERRNO_NOTCAPABLE);
 }
 assert.equal(fd.opens.length,0);
 const {base,inherit}=get(fd,'read');
 assert.equal(fd.path_open(1,'ase/__init__.py',0,base,inherit,0).fd_obj.file.readonly,true);
 assert.equal(fd.opens[0][4]&BigInt(defs.RIGHTS_FD_DATASYNC),0n);
});
test('opened child directory inherits the same strict read-only boundary',()=>{
 assert.equal(typeof policy.bindAseReadOnlyDirectory,'function','descriptor guard not yet installed');
 const child=new DirectoryFd(), parent=mount(new DirectoryFd(child));
 const req=get(parent,'read');
 const result=parent.path_open(1,'ase',defs.OFLAGS_DIRECTORY,req.base,req.inherit,0);
 assert.equal(result.fd_obj,child);
 const w=get(child,'write');
 assert.equal(child.path_open(1,'__init__.py',0,w.base,w.inherit,0).ret,defs.ERRNO_NOTCAPABLE);
 const r=get(child,'read');
 assert.equal(child.path_open(1,'__init__.py',0,r.base,r.inherit,0).ret,0);
});
test('creation, truncate, append and explicit write rights never reach the backend',()=>{
 assert.equal(typeof policy.bindAseReadOnlyDirectory,'function','descriptor guard not yet installed');
 const fd=mount(new DirectoryFd());
 const {base,inherit}=get(fd,'read');
 for(const [oflag,rights,fdflag]of [[defs.OFLAGS_CREAT,base,0],[defs.OFLAGS_TRUNC,base,0],
  [0,base,defs.FDFLAGS_APPEND],[0,BigInt(defs.RIGHTS_FD_WRITE),0]]) {
  assert.equal(fd.path_open(1,'ase/a.py',oflag,rights,inherit,fdflag).ret,defs.ERRNO_NOTCAPABLE);
 }
 assert.equal(fd.opens.length,0);
});

test('opened children expose normal reads but deny mutation callbacks',()=>{
 const file={file:{readonly:true},fd_read:()=>({ret:0,data:new Uint8Array([11])})};
 const fd=mount(new DirectoryFd(file));
 const {base,inherit}=get(fd,'read');
 const r=fd.path_open(0,'ase/__init__.py',0,base,inherit,0);
 assert.equal(r.ret,0);
 assert.deepEqual(r.fd_obj.fd_read(1),{ret:0,data:new Uint8Array([11])});
 for(const f of ['fd_allocate','fd_sync','fd_datasync','fd_filestat_set_size',
  'fd_filestat_set_times','fd_fdstat_set_flags']){
  assert.equal(r.fd_obj[f](),76);
 }
 assert.deepEqual(r.fd_obj.fd_write(new Uint8Array(0)),{ret:76,nwritten:0});
 assert.deepEqual(r.fd_obj.fd_pwrite(new Uint8Array(0),0n),{ret:76,nwritten:0});
 assert.equal(fd.path_create_directory('unused'),76);
 assert.equal(fd.path_unlink_file('unused'),76);
 assert.deepEqual(fd.path_unlink('unused'),{ret:76,inode_obj:null});
});
