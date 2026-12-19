import assert from 'node:assert/strict';
import {test} from 'node:test';
import fs from 'node:fs';
import path from 'node:path';

const mount=await import('./dask_mount.mjs').catch(error=>{
 if(error.code==='ERR_MODULE_NOT_FOUND' && error.url?.endsWith('/dask_mount.mjs'))return {};
 throw error;
});
const bootstrap=fs.readFileSync(new URL('./dask_project_bootstrap.py',import.meta.url),'utf8');
const fixtureDir=process.env.LX_DASK_CI_PREPARED;
function container(rows,raw) {
 const h=Buffer.from(JSON.stringify({schema:'lx.directory/v1',files:rows}));
 const f=Buffer.alloc(12);
 f.write('LXDIR001'); f.writeUInt32BE(h.length,8);
 return Buffer.concat([f,h,Buffer.from(raw)]);
}

test('the additive Dask fixture entrance is defined',()=>{
 assert.equal(typeof mount.admitDaskSnapshot,'function','Dask fixed entry not implemented');
});
test('safe Dask YAML read can only be reached through the bounded directory parser',()=>{
 assert.equal(typeof mount.parseDaskDirectory,'function');
 const raw=container([{path:'dask/dask.yaml',bytes:3}], 'x:y');
 const r=mount.parseDaskDirectory(raw);
 raw.fill(0);
 assert.equal(r.count,1);
 assert.equal(r.tree.get('dask').get('dask.yaml').toString(),'x:y');
});
for(const [desc,raw]of [
 ['other distribution',container([{path:'ase/p.py',bytes:1}],'x')],
 ['outside mount',container([{path:'dask/../p.py',bytes:1}],'x')],
 ['native object',container([{path:'dask/p.so',bytes:1}],'x')],
 ['duplicate entry',container([{path:'dask/a.py',bytes:1},{path:'dask/a.py',bytes:1}],'xx')],
 ['file/directory collision',container([{path:'dask/a.py',bytes:0},{path:'dask/a.py/b.py',bytes:0}],'')],
 ['oversize file',container([{path:'dask/a.py',bytes:1024*1024+1}],'')],
 ['oversize snapshot',Buffer.alloc(2*1024*1024+1)],
 ['truncated content',container([{path:'dask/a.py',bytes:2}],'x')],
 ['trailing data',container([{path:'dask/a.py',bytes:1}],'xx')],
 ['more than 256 entries',container(Array.from({length:257},(_,i)=>({path:'dask/p'+i+'.py',bytes:0})), '')],
]) test('directory refuses '+desc,()=>{
 assert.throws(()=>mount.parseDaskDirectory(raw),{message:'invalid_dask_lxdir_snapshot'});
});
test('well-formed but non-pinned material is not admitted',()=>{
 const no=container([{path:'dask/dask.yaml',bytes:3}], 'x:y');
 assert.throws(()=>mount.admitDaskSnapshot(bootstrap,{fuel:650_000_000,daskFixture:{
  schema:mount.capsuleSchema,project:Buffer.alloc(1),directory:no,dependencyA:Buffer.alloc(1),dependencyB:Buffer.alloc(1),
 }}),{message:'unapproved_dask_ci_fixture'});
});
test('only the complete original four objects and original launcher work',{skip:!fixtureDir},()=>{
 const file=(name)=>fs.readFileSync(path.join(fixtureDir,name));
 const daskFixture={schema:mount.capsuleSchema,project:file('project.bin'),directory:file('directory_dependency.bin'),
  dependencyA:file('small_dependency_a.bin'),dependencyB:file('small_dependency_b.bin')};
 const opts={fuel:650_000_000,daskFixture};
 const r=mount.admitDaskSnapshot(bootstrap,opts);
 assert(r.tree.get('dask').get('dask.yaml').length>0);
 assert.deepEqual(r.files.map(([name,v])=>[name,v.length]),
  [['project.zip',769],['dependency-0.zip',256838],['dependency-1.zip',256168]]);
 const bad=Buffer.from(daskFixture.dependencyB);bad[bad.length-1]^=1;
 for(const extra of [{fuel:650_000_001},{workspaceFiles:[]},{datasetBytes:Buffer.alloc(1)},
  {projectFiles:[]},{dependencyFiles:[]},{dependencyBootstrap:''},{artifact:'png'},
  {daskFixture:{...daskFixture,dependencyB:bad}},
  {daskFixture:{...daskFixture,dependencyA:daskFixture.dependencyB,dependencyB:daskFixture.dependencyA}},
  {daskFixture:{...daskFixture,other:Buffer.alloc(1)}},
 ])assert.throws(()=>mount.admitDaskSnapshot(bootstrap,{...opts,...extra}),{message:'unapproved_dask_ci_fixture'});
 assert.throws(()=>mount.admitDaskSnapshot(bootstrap+'\n',opts),{message:'unapproved_dask_ci_fixture'});
});


const rights={RIGHTS_FD_DATASYNC:1,RIGHTS_FD_READ:2,RIGHTS_FD_SEEK:4,RIGHTS_FD_TELL:32,
 RIGHTS_FD_WRITE:64,RIGHTS_PATH_OPEN:8192,RIGHTS_FD_READDIR:16384,RIGHTS_PATH_FILESTAT_GET:262144,
 RIGHTS_FD_FILESTAT_GET:2097152,OFLAGS_DIRECTORY:2,OFLAGS_CREAT:1,FDFLAGS_NONBLOCK:4,ERRNO_NOTCAPABLE:76};
class Folder {
 constructor(child){this.child=child;this.calls=0;}
 fd_fdstat_get(){return {ret:0,fdstat:{fs_rights_base:0n,fs_rights_inherited:0n}};}
 path_open(){this.calls++;return {ret:0,fd_obj:this.child};}
}
test('independent Dask root and derived handles expose reads and reject changes',()=>{
 const file={file:{readonly:true},fd_read:()=>({ret:0,data:Buffer.from('data')})};
 const f=new Folder(file), d=mount.protectDaskMount(new Folder(f),Folder,rights);
 const info=d.fd_fdstat_get().fdstat.fs_rights_inherited;
 assert.equal(info&64n,0n);
 assert.equal(d.path_open(0,'dask',0,1n,info,0).ret,76);
 assert.equal(d.path_open(0,'dask',0,3n,info,0).ret,76);
 assert.equal(d.calls,0);
 assert.equal(d.path_open(0,'dask',2,2n,info,0).fd_obj,f);
 const inherit=f.fd_fdstat_get().fdstat.fs_rights_inherited;
 assert.equal(f.path_open(0,'dask.yaml',0,1n,inherit,0).ret,76);
 assert.equal(f.path_open(0,'dask.yaml',rights.OFLAGS_CREAT,2n,inherit,0).ret,76);
 const a=f.path_open(0,'dask.yaml',0,2n,inherit,0);
 assert.equal(a.fd_obj.fd_read(4).data.toString(),'data');
 assert.equal(a.fd_obj.fd_filestat_set_size(4n),76);
 assert.deepEqual(a.fd_obj.fd_write(new Uint8Array(0)),{ret:76,nwritten:0});
 assert.equal(f.path_create_directory('unused'),76);
});
