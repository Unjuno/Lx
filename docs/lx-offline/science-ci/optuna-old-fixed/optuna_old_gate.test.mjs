import assert from 'node:assert/strict';
import {test} from 'node:test';
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const gate=await import('./optuna_old_gate.mjs').catch(e=>{
 if(e.code==='ERR_MODULE_NOT_FOUND'&&e.url?.endsWith('/optuna_old_gate.mjs'))return {};
 throw e;
});
const read=n=>fs.readFileSync(new URL(n,import.meta.url),'utf8');
const oracle=fileURLToPath(new URL('../../legacy-optuna-grid/verify_stdout.py',import.meta.url));
const code=read('./optuna_old_bootstrap.py');
const rawSaved=read('../../legacy-optuna-grid/wasi-terminal.json');
const old=JSON.parse(rawSaved), prepared=process.env.LX_OPTUNA_OLD_PREPARED;
function wrap(files,s=''){
 const hdr=Buffer.from(JSON.stringify({schema:'lx.directory/v1',files}));
 const header=Buffer.alloc(12);
 header.write('LXDIR001');header.writeUInt32BE(hdr.length,8);
 return Buffer.concat([header,hdr,Buffer.from(s)]);
}
test('exact old Optuna gate is separate from general CI inputs',()=>{
 assert.equal(typeof gate.admitOldOptuna,'function','old fixture entrance missing');
 const bytes=wrap([{path:'optuna/__init__.py',bytes:1}],'a');
 const i=gate.parseOldOptunaDirectory(bytes);
 bytes.fill(0);
 assert.equal(i.tree.get('optuna').get('__init__.py').toString(),'a');
 assert.throws(()=>gate.admitOldOptuna(code,{fuel:650_000_000,...i}),{message:'unapproved_old_optuna_fixture'});
});
for (const [name,buf] of [
 ['outside package',wrap([{path:'dask/a.py',bytes:1}],'x')],
 ['parent entry',wrap([{path:'optuna/../a.py',bytes:1}],'x')],
 ['native extension',wrap([{path:'optuna/a.so',bytes:1}],'x')],
 ['duplicate path',wrap([{path:'optuna/a.py',bytes:0},{path:'optuna/a.py',bytes:0}])],
 ['ambiguous file and directory',wrap([{path:'optuna/x.py',bytes:0},{path:'optuna/x.py/y.py',bytes:0}])],
 ['trailing bytes',wrap([{path:'optuna/a.py',bytes:0}],'x')],
 ['truncated member',wrap([{path:'optuna/a.py',bytes:9}],'x')],
 ['over-limit length',Buffer.alloc(2*1024*1024+1)],
]) test('old Optuna directory rejects '+name,()=>{
 assert.throws(()=>gate.parseOldOptunaDirectory(buf),{message:'invalid_old_optuna_directory'});
});
test('only unchanged old 4 objects and fixed launcher are admitted',{skip:!prepared},()=>{
 const read=(n)=>fs.readFileSync(path.join(prepared,n+'.bin'));
 const capsule={schema:gate.schema,project:read('project'),directory:read('directory_dependency'),
  dependencyA:read('small_dependency_a'),dependencyB:read('small_dependency_b')};
 const opts={fuel:650_000_000,optunaOldFixture:capsule};
 const q=gate.admitOldOptuna(code,opts);
 assert.equal(q.tree.get('optuna').get('storages').get('_rdb').get('storage.py').length>0,true);
 assert.deepEqual(q.files.map(([p,b])=>[p,b.length]),
  [['project.zip',685],['dependency-0.zip',85885],['dependency-1.zip',182420]]);
 const other=Buffer.from(capsule.directory);
 other[other.length-1]^=1;
 for(const bad of [{...opts,fuel:650_000_001},{...opts,workspaceFiles:[]},{...opts,projectFiles:[]},
  {...opts,datasetBytes:Buffer.alloc(1)},{...opts,dependencyFiles:[]},{...opts,dependencyBootstrap:''},
  {...opts,artifact:'png'},{...opts,optunaOldFixture:{...capsule,directory:other}},
  {...opts,optunaOldFixture:{...capsule,dependencyB:capsule.dependencyA}}]){
  assert.throws(()=>gate.admitOldOptuna(code,bad),{message:'unapproved_old_optuna_fixture'});
 }
 assert.throws(()=>gate.admitOldOptuna(code+'\n',opts),{message:'unapproved_old_optuna_fixture'});
});
function check(raw){
 return spawnSync('python3',['-SIB',oracle],{input:raw,encoding:'utf8',timeout:5000,maxBuffer:4096});
}
test('independent old arithmetic ledger recheck, zero new guests',()=>{
 assert.equal(createHash('sha256').update(old.output).digest('hex'),
 '3d0962904daf14e0f5975e9f1c66c5f281bf2f5d9dfea0e89dacbf804cb2eea4');
 const r=check(old.output);
 assert.equal(r.status,0,r.stderr);
 assert.deepEqual(JSON.parse(r.stdout),{argmin:2,expected_losses:[4,1,1,0],minimum:0,optuna:'4.3.0',trial_order:[0,1,3,2]});
});
test('wrong old order, optimum, trial value and declared version are rejected',()=>{
 const original=JSON.parse(old.output);
 for(const raw of [
  JSON.stringify({...original,trials:[...original.trials].reverse()}),
  JSON.stringify({...original,best_params:{x:1}}),
  old.output.replace('"v":4.0','"v":5.0'),
  old.output.replace('"4.3.0"','"4.3.1"'),
  old.output.replace('"best_value":0.0','"best_value":0.0,"best_value":0.0'),
 ]) assert.notEqual(check(raw).status,0);
});
