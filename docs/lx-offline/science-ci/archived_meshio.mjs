/** Original meshio VTU operations and local archive, not a Sites named FD. */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { openPublicV59, readDiskArchive } from '../legacy-numpy-scipy-pandas/archive_smoke.mjs';

const self=fileURLToPath(import.meta.url);
const app=fileURLToPath(new URL('../../../sites/l1/examples/mesh-vtu-app/',import.meta.url));
const pin='642ef78794107a42eaf94ea9f44ebd1000ac608c19988feedd35d695e6a6dcb7';
const commit='b2ee99842e119901349fdeee06b5bf61e01f450a';
const fixture=path.join(app,'fixtures/legacy-triangle.json'), oracle=path.join(app,'verify_vtu_result.py');
const fuel=650_000_000;
const sha=b=>createHash('sha256').update(b).digest('hex');
const save=(file,row)=>fs.writeFileSync(file,JSON.stringify(row)+'\n',{flag:'wx',mode:0o600});

function bytes(p,n) {
  const stat=fs.lstatSync(p);
  assert(stat.isFile()&&stat.size>0&&stat.size<=n,'bounded local input');
  const b=fs.readFileSync(p);
  assert.equal(b.length,stat.size);
  return b;
}
function blob(name,size,git) {
  const b=bytes(path.join(app,name),size);
  assert.equal(b.length,size);
  const header=Buffer.from('blob '+b.length+'\0');
  assert.equal(createHash('sha1').update(header).update(b).digest('hex'),git,name);
  return b;
}
function run(cmd,args,input) {
  const p=spawnSync(cmd,args,{input,encoding:'utf8',timeout:25_000,maxBuffer:32_768,
    env:{...process.env,OPENBLAS_NUM_THREADS:'1',OMP_NUM_THREADS:'1'}});
  if(p.error)throw p.error;
  assert.equal(p.status,0,p.stderr.slice(0,1000));
  assert.equal(p.stderr,'');
  return p.stdout;
}
function ids(mode) {
  assert(['public-v59-wasi','native'].includes(mode));
  const id=n=>sha('lx/ci-meshio-disk/v1:'+mode+':'+pin+':'+n);
  return {job_id:id('job').slice(0,32),expected_attempt_id:id('attempt').slice(0,32),
    expected_runtime_build:id('local-build')};
}
function program(mode, profile, original) {
  const validator=blob('lx_mesh_input.py',3951,'62650dc56fa3c5eaa22f781e66f67702c9a55b21');
  const producer=blob('lx_meshio_project.py',3070,'c58470eeca3e959611c0665495a4bf1505da9ae6');
  const encoded=b=>JSON.stringify(b.toString('base64'));
  // Use the existing producer's write/read operations. Only the result channel
  // changes from a named FD to an ASCII envelope carrying the original VTU.
  return [
    'import base64,hashlib,json,sys,types',
    'sys.path.insert(0,'+JSON.stringify(mode==='native'?profile:'/work/project.zip')+')',
    'v=types.ModuleType("lx_mesh_input")',
    'exec(compile(base64.b64decode('+encoded(validator)+'),"lx_mesh_input.py","exec"),v.__dict__)',
    'sys.modules["lx_mesh_input"]=v',
    'm={"__name__":"lx_meshio_project"}',
    'exec(compile(base64.b64decode('+encoded(producer)+'),"lx_meshio_project.py","exec"),m)',
    'raw=base64.b64decode('+encoded(original)+')',
    'out=m["export_vtu"](v.validate(raw))',
    'assert 0 < len(out) <= 2048',
    'import numpy as np',
    'print(json.dumps({"vtu_base64":base64.b64encode(out).decode("ascii"),"vtu_sha256":hashlib.sha256(out).hexdigest(),"input_sha256":hashlib.sha256(raw).hexdigest(),"numpy":np.__version__},sort_keys=True,separators=(",",":")))',
  ].join('\n')+'\n';
}
async function smoke(mode,dir,profile,media) {
  const pinID=ids(mode), bundle=bytes(profile,71_156);
  assert.equal(bundle.length,71_156);
  assert.equal(sha(bundle),pin);
  const input=blob('fixtures/legacy-triangle.json',109,'8271f4ac4e470fa89b184fdb70526cdc14bacba8');
  const code=program(mode,profile,input);
  fs.mkdirSync(dir,{mode:0o700});
  let t;
  if(mode==='public-v59-wasi') {
    const wasi=await openPublicV59(media);
    t=wasi(code,{fuel,projectFiles:[{name:'project.zip',data:bundle}]});
    assert(Number.isInteger(t.fuel_used)&&t.fuel_used>0&&t.fuel_used<=fuel);
  } else t={stdout:run('python3',['-IB','-c',code]),stderr:'',exit_code:0,termination:null,fuel_used:null};
  assert.equal(t.exit_code,0);
  assert.equal(t.termination,null);
  assert.equal(t.stderr,'');
  assert(t.stdout.endsWith('\n')&&Buffer.byteLength(t.stdout)<4000);
  const inputSHA=sha(input), envelope=JSON.parse(t.stdout);
  assert.equal(envelope.input_sha256,inputSHA);
  if(mode==='public-v59-wasi')assert.equal(envelope.numpy,'2.5.4');
  save(path.join(dir,'archive.json'),{job_id:pinID.job_id,attempt_id:pinID.expected_attempt_id,
    runtime_build:pinID.expected_runtime_build,state:'succeeded',execution_stop_observed:true,
    result:{stdout:t.stdout,stdout_sha256:sha(t.stdout),profile_sha256:pin,input_sha256:inputSHA,
      exit_code:0,fuel_used:t.fuel_used}});
  const results=[1,2].map(n=>{
    const row=JSON.parse(run(process.execPath,[self,'--read',mode,dir]));
    assert.equal(row.evidence_schema,'lx.archived-result/v1');
    assert.equal(row.read_source,'retained_archive');
    assert.equal(row.job_id,pinID.job_id);
    assert.equal(row.attempt_id,pinID.expected_attempt_id);
    assert.equal(row.runtime_build,pinID.expected_runtime_build);
    assert.equal(row.execution_stop_observed,true);
    assert.equal(row.result.exit_code,0);
    assert.equal(row.result.input_sha256,inputSHA);
    assert.equal(row.result.profile_sha256,pin);
    assert.equal(sha(row.result.stdout),row.result.stdout_sha256);
    save(path.join(dir,'read-'+n+'.json'),row);
    return row;
  });
  assert.deepEqual(results[0],results[1]);
  const saved=JSON.parse(results[1].result.stdout), artifact=Buffer.from(saved.vtu_base64,'base64');
  assert.deepEqual(Object.keys(saved).sort(),['input_sha256','numpy','vtu_base64','vtu_sha256']);
  assert.equal(saved.input_sha256,inputSHA);
  assert.equal(artifact.toString('base64'),saved.vtu_base64);
  assert(artifact.length>0&&artifact.length<=2048);
  assert.equal(sha(artifact),saved.vtu_sha256);
  blob('verify_vtu_result.py',5469,'103603b3da4dcc33b56bf41f212c54d84992362c');
  const check=JSON.parse(run('python3',['-SIB',oracle,fixture],artifact));
  assert.deepEqual(check,{arrays:5,scalars:17,points:3,triangles:1,field_sum:6,
    bytes:artifact.length,sha256:saved.vtu_sha256});
  fs.writeFileSync(path.join(dir,'mesh.vtu'),artifact,{flag:'wx',mode:0o600});
  const absent=path.join(dir,'missing');
  fs.mkdirSync(absent,{mode:0o700});
  assert.deepEqual(JSON.parse(run(process.execPath,[self,'--read',mode,absent])),
    {code:'archive_result_not_found',safe_to_retry:false});
  assert.deepEqual(fs.readdirSync(absent),[]);
  const report={case:'meshio',mode,archive_scope:'local-disk-support-adapter',named_fd_tested:false,
    sites_calls:0,original_case_executions:1,fresh_wasi_executions:Number(mode==='public-v59-wasi'),
    same_attempt_archive_reads:2,missing_archive_refused:true,profile_sha256:pin,
    upstream_meshio_commit:commit,numpy:saved.numpy,input_sha256:inputSHA,fuel_used:t.fuel_used,certificate:check};
  save(path.join(dir,'evidence.json'),report);
  console.log(JSON.stringify(report));
}
const [mode,dir,profile,media,extra]=process.argv.slice(2);
if(mode==='--read') {
  assert(dir&&profile&&!media&&!extra);
  console.log(JSON.stringify(await readDiskArchive(path.resolve(profile),ids(dir))));
} else {
  assert(dir&&profile&&!extra&&(mode==='public-v59-wasi'?media:!media),
    'usage: archived_meshio.mjs native|public-v59-wasi NEW_DIR FIXED_PROFILE_ZIP [PINNED_PUBLIC_V59]');
  await smoke(mode,path.resolve(dir),path.resolve(profile),media&&path.resolve(media));
}
