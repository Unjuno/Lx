/** Original L37 three-level Poisson, isolated local archive; no Sites or named FD. */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { openPublicV59, readDiskArchive } from '../legacy-numpy-scipy-pandas/archive_smoke.mjs';
const self=fileURLToPath(import.meta.url);
const here=fileURLToPath(new URL('.',import.meta.url));
const source=fileURLToPath(new URL('../legacy-poisson-three-level/',import.meta.url));
const srcGit='bd5e07690a970d15d6015c79c34ecb0eeade05e0', oracleGit='0b23e8080fb382ed2d57f478405b877e01140074';
const savedSHA='44160a5363f9c13e716a9f821a220abb5061dc98218472eee227519fc9991e89';
const femRef='f598e787feadcc63f077e41bf95d93a784f6c172',maxFuel=650_000_000;
const hash=b=>createHash('sha256').update(b).digest('hex');
function read(file,limit) {
  const stat=fs.lstatSync(file);
  assert(stat.isFile()&&stat.size>0&&stat.size<=limit,'local file bounds');
  const data=fs.readFileSync(file);
  assert.equal(data.length,stat.size);
  return data;
}
function pin(name,length,git) {
  const data=read(path.join(source,name),length);
  assert.equal(data.length,length);
  assert.equal(createHash('sha1').update(Buffer.from('blob '+data.length+'\0')).update(data).digest('hex'),git,name);
  return data;
}
const save=(file,v)=>fs.writeFileSync(file,JSON.stringify(v)+'\n',{flag:'wx',mode:0o600});
function run(exe,args,input) {
  const p=spawnSync(exe,args,{input,encoding:'utf8',timeout:25_000,maxBuffer:48_000,
    env:{...process.env,OPENBLAS_NUM_THREADS:'1',OMP_NUM_THREADS:'1'}});
  if(p.error)throw p.error;
  assert.equal(p.status,0,p.stderr.slice(0,1000));
  assert.equal(p.stderr,'');
  return p.stdout;
}
function ids(mode) {
  assert(['saved-wasi-readback','public-v59-wasi','native'].includes(mode),'unknown mode');
  const key=s=>hash('lx/science-ci/poisson-fem/v1:'+mode+':'+srcGit+':'+s);
  return {job_id:key('job').slice(0,32),expected_attempt_id:key('attempt').slice(0,32),
    expected_runtime_build:key('local-build')};
}
async function produce(mode,fixed,profile,media) {
  if(mode==='saved-wasi-readback') {
    const saved=JSON.parse(pin('wasi-terminal.json',4885,'f1e77e14f9caf892eff5004b10531c5c136b85fd'));
    assert.equal(saved.output.stop_observed,true);
    assert.equal(saved.output.state,'succeeded');
    assert.equal(saved.invocations,1);
    assert.equal(saved.std_output_sha256,savedSHA);
    assert.equal(hash(saved.output.result.stdout),savedSHA);
    return {t:saved.output.result,bundleSHA:null,executions:0};
  }
  // Inspect every upstream member (including metadata) and read exactly the
  // same immutable ZIP bytes that were admitted by the independent Python tool.
  const inspected=JSON.parse(run('python3',['-SIB',path.join(here,'prepare_poisson_profile.py'),'inspect',profile]));
  assert.equal(inspected.source_commit,femRef);
  assert.equal(inspected.source_and_license_members,136);
  assert.equal(inspected.package_identity_records,1);
  const bundle=read(profile,256*1024);
  assert.equal(inspected.bytes,bundle.length);
  assert.equal(inspected.sha256,hash(bundle));
  const location=mode==='native'?profile:'/work/project.zip';
  // Only the import path changes. The archived scientific fixture is unchanged.
  const code='import sys\nsys.path.insert(0,'+JSON.stringify(location)+')\n'+fixed.toString('utf8');
  let t;
  if(mode==='public-v59-wasi') {
    const wasi=await openPublicV59(media);
    t=wasi(code,{fuel:maxFuel,projectFiles:[{name:'project.zip',data:bundle}]});
  } else t={stdout:run('python3',['-IB','-c',code]),stderr:'',termination:null,exit_code:0,fuel_used:null};
  return {t,bundleSHA:inspected.sha256,executions:1};
}
async function smoke(mode,dir,profile,media) {
  const id=ids(mode), fixed=pin('lx_legacy_poisson_fem.py',1752,srcGit);
  fs.mkdirSync(dir,{mode:0o700});
  const {t,bundleSHA,executions}=await produce(mode,fixed,profile,media);
  assert.equal(t.termination,null);
  assert.equal(t.exit_code,0);
  assert.equal(t.stderr,'');
  assert(t.stdout.endsWith('\n')&&Buffer.byteLength(t.stdout)<=1800);
  const body=JSON.parse(t.stdout);
  assert.equal(body['scikit-fem'],'11.0.0');
  if(mode!=='native') {
    assert(Number.isInteger(t.fuel_used)&&t.fuel_used>0&&t.fuel_used<=maxFuel);
    assert.equal(body.numpy,'2.5.4');
    assert.equal(body.scipy,'1.18.1');
  }
  const stdoutSHA=hash(t.stdout);
  save(path.join(dir,'archive.json'),{job_id:id.job_id,attempt_id:id.expected_attempt_id,
    runtime_build:id.expected_runtime_build,state:'succeeded',execution_stop_observed:true,
    result:{stdout:t.stdout,stdout_sha256:stdoutSHA,source_sha256:hash(fixed),profile_sha256:bundleSHA,
      fuel_used:t.fuel_used,exit_code:0}});
  const copies=[1,2].map(n=>{
    const a=JSON.parse(run(process.execPath,[self,'--read',mode,dir]));
    assert.equal(a.evidence_schema,'lx.archived-result/v1');
    assert.equal(a.read_source,'retained_archive');
    assert.equal(a.job_id,id.job_id);
    assert.equal(a.attempt_id,id.expected_attempt_id);
    assert.equal(a.runtime_build,id.expected_runtime_build);
    assert.equal(a.execution_stop_observed,true);
    assert.equal(a.result.exit_code,0);
    assert.equal(a.result.source_sha256,hash(fixed));
    assert.equal(a.result.profile_sha256,bundleSHA);
    assert.equal(hash(a.result.stdout),stdoutSHA);
    assert.equal(a.result.stdout_sha256,stdoutSHA);
    save(path.join(dir,'read-'+n+'.json'),a);
    return a;
  });
  assert.deepEqual(copies[0],copies[1]);
  pin('verify_stdout.py',3843,oracleGit);
  const oracle=JSON.parse(run('python3',['-SIB',path.join(source,'verify_stdout.py')],Buffer.from(copies[1].result.stdout)));
  assert.equal(oracle.levels,3);
  assert.deepEqual(oracle.dofs,[81,289,1089]);
  assert.equal(oracle.probes,9);
  const missing=path.join(dir,'missing');
  fs.mkdirSync(missing,{mode:0o700});
  assert.deepEqual(JSON.parse(run(process.execPath,[self,'--read',mode,missing])),
    {code:'archive_result_not_found',safe_to_retry:false});
  assert.deepEqual(fs.readdirSync(missing),[]);
  const proof={case:'poisson-fem',mode,archive_scope:'local-disk-support-adapter',named_fd_tested:false,
    sites_calls:0,original_case_executions:executions,fresh_wasi_executions:Number(mode==='public-v59-wasi'),
    same_attempt_archive_reads:2,missing_archive_refused:true,scikit_fem_commit:femRef,profile_sha256:bundleSHA,
    fuel_used:t.fuel_used,source_sha256:hash(fixed),stdout_sha256:stdoutSHA,
    l2_errors:body.rows.map(r=>r.l2_error),ratios:body.ratios,oracle};
  save(path.join(dir,'evidence.json'),proof);
  console.log(JSON.stringify(proof));
}
const [mode,dir,profile,media,extra]=process.argv.slice(2);
if(mode==='--read') {
  assert(dir&&profile&&!media&&!extra);
  console.log(JSON.stringify(await readDiskArchive(path.resolve(profile),ids(dir))));
} else {
  assert(dir&&!extra&&(mode==='public-v59-wasi'?profile&&media:mode==='native'?profile&&!media:!profile&&!media),
    'usage: archived_poisson.mjs MODE NEW_DIR [VERIFIED_SOURCE_PROFILE [PINNED_PUBLIC_V59]]');
  await smoke(mode,path.resolve(dir),profile&&path.resolve(profile),media&&path.resolve(media));
}
