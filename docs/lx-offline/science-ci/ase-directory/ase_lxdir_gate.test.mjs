import assert from 'node:assert/strict';
import {test} from 'node:test';
import fs from 'node:fs';
import path from 'node:path';
import {admitAseSnapshot,parseAseDirectory} from './ase_lxdir_gate.mjs';

const boot=fs.readFileSync(new URL('./ase_project_bootstrap.py',import.meta.url),'utf8');
function envelope(files, schema='lx.directory/v1', suffix='') {
 const header=Buffer.from(JSON.stringify({schema,files}));
 const head=Buffer.alloc(12);
 head.write('LXDIR001',0,'ascii');
 head.writeUInt32BE(header.length,8);
 return Buffer.concat([head,header,Buffer.from(suffix)]);
}
for(const [name,value]of [
 ['wrong version',envelope([{path:'ase/a.py',bytes:1}],'lx.directory/v0','a')],
 ['wrong magic',Buffer.alloc(20)],
 ['header out of bounds',Buffer.concat([Buffer.from('LXDIR001'),Buffer.alloc(4,255),Buffer.from('a')])],
 ['empty directory',envelope([])],
 ['absolute path',envelope([{path:'/ase/a.py',bytes:1}],undefined,'a')],
 ['parent segment',envelope([{path:'ase/../a.py',bytes:1}],undefined,'a')],
 ['non-ASE namespace',envelope([{path:'numpy/a.py',bytes:1}],undefined,'a')],
 ['native extension',envelope([{path:'ase/a.so',bytes:1}],undefined,'a')],
 ['duplicate path',envelope([{path:'ase/a.py',bytes:1},{path:'ase/a.py',bytes:1}],undefined,'ab')],
 ['unsorted paths',envelope([{path:'ase/b.py',bytes:1},{path:'ase/a.py',bytes:1}],undefined,'ab')],
 ['file-parent collision',envelope([{path:'ase/a.py',bytes:1},{path:'ase/a.py/b.py',bytes:1}],undefined,'ab')],
 ['unrecognized row property',envelope([{path:'ase/a.py',bytes:1,kind:'symlink'}],undefined,'a')],
 ['truncated payload',envelope([{path:'ase/a.py',bytes:2}],undefined,'a')],
 ['trailing payload',envelope([{path:'ase/a.py',bytes:1}],undefined,'aa')],
 ['too many files',envelope(Array.from({length:257},(_,i)=>({path:'ase/a'+String(i).padStart(3,'0')+'.py',bytes:0})))],
 ['per file byte cap',envelope([{path:'ase/a.py',bytes:1024*1024+1}])],
 ['container byte cap',Buffer.alloc(2*1024*1024+1)],
]) test('read-only directory structure rejects '+name,()=>{
 assert.throws(()=>parseAseDirectory(value),{message:'invalid_ase_directory_snapshot'});
});

test('bounded format parser retains a private byte snapshot',()=>{
 const raw=envelope([{path:'ase/geometry/a.py',bytes:1}],undefined,'a');
 const p=parseAseDirectory(raw);
 raw.fill(0);
 assert.equal(p.count,1);assert.equal(p.tree.get('ase').get('geometry').get('a.py').toString(),'a');
});
test('shape-valid but non-authorized Directory cannot enter the local fixture route',()=>{
 const no=envelope([{path:'ase/a.py',bytes:1}],undefined,'a');
 assert.throws(()=>admitAseSnapshot(boot,{fuel:650_000_000,projectFiles:[{name:'project.zip',data:Buffer.from('z')}],
  aseCiDirectoryBytes:no}),{message:'unapproved_ase_ci_fixture'});
});
const ready=process.env.LX_ASE_CI_PREPARED;
test('only exact wheel-derived directory and fixed Project can enter', {skip:!ready},()=>{
 const project=fs.readFileSync(path.join(ready,'project.zip'));
 const directory=fs.readFileSync(path.join(ready,'ase.lxd'));
 const opts={fuel:650_000_000,projectFiles:[{name:'project.zip',data:project}],aseCiDirectoryBytes:directory};
 const old=admitAseSnapshot(boot,opts);
 assert(old.get('ase').get('__init__.py').length===400);
 assert.equal(old.get('ase-3.25.0.dist-info').get('licenses').size,3);
 const bad=Buffer.from(directory);bad[bad.length-1]^=1;
 const wrongZip=Buffer.from(project);wrongZip[wrongZip.length-1]^=1;
 for(const patch of [{fuel:650_000_001},{workspaceFiles:[]},{datasetBytes:Buffer.alloc(1)},
  {dependencyFiles:[]},{dependencyBootstrap:''},{artifact:'png'},{aseCiDirectoryBytes:bad},
  {projectFiles:[{name:'dep.zip',data:project}]},
  {projectFiles:[{name:'project.zip',data:wrongZip}]},
  {projectFiles:[...opts.projectFiles,{name:'dependencies.zip',data:project}]},
 ]) assert.throws(()=>admitAseSnapshot(boot,{...opts,...patch}),{message:'unapproved_ase_ci_fixture'});
 assert.throws(()=>admitAseSnapshot(boot+'\n',opts),{message:'unapproved_ase_ci_fixture'});
});
