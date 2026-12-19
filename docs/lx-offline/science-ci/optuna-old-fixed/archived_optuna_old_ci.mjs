// One original Optuna 4.3.0 GridSampler, only in isolated public LX CI.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {createHash,randomBytes} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {readDiskArchive} from '../../legacy-numpy-scipy-pandas/archive_smoke.mjs';
import {admitOldOptuna,bootPin,mediaPins,schema} from './optuna_old_gate.mjs';

const here=fileURLToPath(new URL('.',import.meta.url)), self=fileURLToPath(import.meta.url);
const sha=b=>createHash('sha256').update(b).digest('hex');
const gitBlob=b=>createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
const fuel=650_000_000;
const baseline='e53acaab2afee0e08755fb7eaad051e072429b76';
const wasm=[44_926_129,'03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652'];
const python=[17_059_767,'b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1'];
const fonts=[9_647_776,'4e7ca73111eb681e91889c923f5d646ea33d91a7356d8c3564e24522eadb8776'];
const loaderPin=[9_901,'a7ceadb26ba18bebd9149ec9c74140bab3b23a4d9e4467c242b5f70ee5dfcbc8'];
const gatePin=[4_431,'d4198f870107d81ce71c36d4052e82030eebc02a37bb2e8f2d7c905b83880f4d'];
const rightsPin=[7_219,'8efdecc51d71bb5d61f9c4e459104ceb96740ad4f796c1456196c0be79bcf9a5'];
const oraclePin=[1_974,'b4176f21b67cb8fa709c1cf89b34c2a7a095e50f0e6890b35fce03a7511305b0'];
const shimPkgPin=[1_373,'4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c'];
const shimNames=['debug.js','fd.js','fs_mem.js','fs_opfs.js','index.js','strace.js','tsconfig.tsbuildinfo','wasi.js','wasi_defs.js'];
const shimInventory='699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9';
const plotTable='bf6cc67d6f3e16b344b537d8bb426338384c8d94';
const oldOutput='3d0962904daf14e0f5975e9f1c66c5f281bf2f5d9dfea0e89dacbf804cb2eea4';
const inputHashes=Object.fromEntries(Object.entries(mediaPins).map(([key,[,digest]])=>[key,digest]));
const build=sha(JSON.stringify([baseline,wasm,python,fonts,loaderPin,gatePin,rightsPin,bootPin,shimPkgPin,shimInventory,plotTable]));
const materialNames={project:'project.bin',directory:'directory_dependency.bin',
 dependencyA:'small_dependency_a.bin',dependencyB:'small_dependency_b.bin'};

function read(file,cap){
 const st=fs.lstatSync(file);
 assert(st.isFile()&&st.size>0&&st.size<=cap,'fixed input type/size');
 const b=fs.readFileSync(file);
 assert.equal(b.length,st.size,'local input changed');
 return b;
}
function pinned(file,[size,digest]){
 const b=read(file,size);
 assert.equal(b.length,size,'fixed length');
 assert.equal(sha(b),digest,'fixed SHA-256');
 return b;
}
function save(file,value){
 const b=value instanceof Uint8Array?value:Buffer.from(JSON.stringify(value)+'\n');
 fs.writeFileSync(file,b,{flag:'wx',mode:0o600});
}
function ids(job,attempt){
 assert(/^[0-9a-f]{32}$/.test(job)&&/^[0-9a-f]{32}$/.test(attempt),'local attempt keys');
 return {job_id:job,expected_attempt_id:attempt,expected_runtime_build:build};
}
function child(binary,args,input){
 const p=spawnSync(binary,args,{input,encoding:'utf8',timeout:5000,maxBuffer:16_384});
 if(p.error)throw p.error;
 assert.equal(p.status,0,p.stderr.slice(0,1000));
 return JSON.parse(p.stdout);
}
function resultRead(dir,id){
 return child(process.execPath,[self,'--read',dir,id.job_id,id.expected_attempt_id]);
}
function materials(media){
 const shim=path.join(media,'shim','dist');
 assert.deepEqual(fs.readdirSync(shim).sort(),shimNames);
 const scripts=shimNames.map(n=>[n,read(path.join(shim,n),65536)]);
 assert.equal(sha(JSON.stringify(scripts.map(([n,b])=>[n,sha(b)]))),shimInventory);
 const descriptor=read(path.join(here,'../../../../recovery/v59/source/fixtures/site-wasi/runtime-archive.json'),200_000);
 assert.equal(gitBlob(descriptor),plotTable);
 return {w:pinned(path.join(media,'python315-metered.wasm'),wasm),
  p:pinned(path.join(media,'old-optuna-python.zip'),python),
  f:pinned(path.join(media,'plot-assets.bin'),fonts),
  table:JSON.parse(descriptor).paths,scriptFiles:scripts,
  pkg:pinned(path.join(media,'shim','package.json'),shimPkgPin)};
}
async function run(prepared,generated,media,out){
 const optunaOldFixture={schema};
 for(const [k,name]of Object.entries(materialNames))
  optunaOldFixture[k]=pinned(path.join(prepared,name),mediaPins[k]);
 const code=pinned(path.join(here,'optuna_old_bootstrap.py'),bootPin).toString('utf8');
 const opts={fuel,optunaOldFixture};
 admitOldOptuna(code,opts);
 const loader=pinned(path.join(generated,'optuna-old-ci-runtime.mjs'),loaderPin);
 const gate=pinned(path.join(here,'optuna_old_gate.mjs'),gatePin);
 // The file contains a previously verified read-only shim guard. Only that
 // guard is shared. No Dask input schema or workload is admitted here.
 const readonly=pinned(path.join(here,'../dask-directory/dask_mount.mjs'),rightsPin);
 const oracle=pinned(path.join(here,'../../legacy-optuna-grid/verify_stdout.py'),oraclePin);
 const p=materials(media);
 const id=ids(randomBytes(16).toString('hex'),randomBytes(16).toString('hex'));
 fs.mkdirSync(out,{mode:0o700});
 const stage=path.join(out,'runtime');
 fs.mkdirSync(path.join(stage,'shim','dist'),{recursive:true,mode:0o700});
 save(path.join(stage,'shim','package.json'),p.pkg);
 for(const [n,b]of p.scriptFiles)save(path.join(stage,'shim','dist',n),b);
 save(path.join(stage,'optuna-old-ci-runtime.mjs'),loader);
 save(path.join(stage,'optuna_old_gate.mjs'),gate);
 save(path.join(stage,'readonly_support.mjs'),readonly);
 const verify=path.join(stage,'verify_stdout.py');
 save(verify,oracle);
 const shm=await import(pathToFileURL(path.join(stage,'shim','dist','index.js')));
 (await import(pathToFileURL(path.join(stage,'readonly_support.mjs')))).checkDaskShim(shm);
 const {createWasiRunner}=await import(pathToFileURL(path.join(stage,'optuna-old-ci-runtime.mjs')));
 const wasi=createWasiRunner(new WebAssembly.Module(p.w),p.p,p.f,p.table);
 // Exactly one scientific guest. Never rerun or substitute the captured output.
 const t=wasi(code,opts);
 assert.equal(t.exit_code,0,String(t.stderr).slice(0,1000));
 assert.equal(t.termination,null);
 assert.equal(t.stderr,'');
 assert.equal(t.stdout_truncated,false);
 assert.equal(t.stderr_truncated,false);
 assert.equal(t.stdout_total_bytes,Buffer.byteLength(t.stdout));
 assert(t.stdout.endsWith('\n')&&Buffer.byteLength(t.stdout)<=1024,'complete result bytes required');
 assert(Number.isInteger(t.fuel_used)&&t.fuel_used>0&&t.fuel_used<=fuel);
 const digest=sha(t.stdout);
 save(path.join(out,'archive.json'),{job_id:id.job_id,attempt_id:id.expected_attempt_id,
  runtime_build:build,state:'succeeded',execution_stop_observed:true,
  result:{stdout:t.stdout,stdout_sha256:digest,artifact_sha256:inputHashes,
   exit_code:0,fuel_used:t.fuel_used}});
 const reads=[1,2].map(i=>{
  const r=resultRead(out,id);
  assert.equal(r.evidence_schema,'lx.archived-result/v1');
  assert.equal(r.read_source,'retained_archive');
  assert.equal(r.job_id,id.job_id);
  assert.equal(r.attempt_id,id.expected_attempt_id);
  assert.equal(r.runtime_build,build);
  assert.equal(r.execution_stop_observed,true);
  assert.equal(r.result.exit_code,0);
  assert.deepEqual(r.result.artifact_sha256,inputHashes);
  assert.equal(r.result.stdout_sha256,digest);
  assert.equal(sha(r.result.stdout),digest);
  save(path.join(out,'read-'+i+'.json'),r);
  return r;
 });
 assert.deepEqual(reads[0],reads[1]);
 const checked=child('python3',['-SIB',verify],Buffer.from(reads[1].result.stdout));
 const missing=path.join(out,'missing');
 fs.mkdirSync(missing,{mode:0o700});
 assert.deepEqual(resultRead(missing,id),{code:'archive_result_not_found',safe_to_retry:false});
 assert.deepEqual(fs.readdirSync(missing),[]);
 const evidence={schema:'lx.ci-optuna-old-fixed/v1',case:'optuna',mode:'v68-derived-old-optuna-only-local-ci',
  original_configuration:{grid:[0,1,2,3],seed:4,trial_count:4,objective:'(x-2)^2'},
  optuna:'4.3.0',baseline_v68_loader_git_blob:baseline,
  wasm_sha256:wasm[1],original_compact_python_zip_sha256:python[1],plot_assets_sha256:fonts[1],
  ci_loader_sha256:loaderPin[1],ci_gate_sha256:gatePin[1],mount_guard_sha256:rightsPin[1],
  bootstrap_sha256:bootPin[1],artifact_sha256:inputHashes,
  readonly_open_passed:true,write_and_readwrite_opens_denied:true,
  job_id:id.job_id,attempt_id:id.expected_attempt_id,runtime_build:build,
  stdout_sha256:digest,same_bytes_as_earlier_local_capture:digest===oldOutput,
  fuel_used:t.fuel_used,archive_scope:'local-disk-support-adapter',
  fresh_wasi_executions:1,same_attempt_archive_reads:2,named_fd_tested:false,sites_calls:0,result:checked};
 save(path.join(out,'evidence.json'),evidence);
 console.log(JSON.stringify(evidence));
}

const [cmd,a,b,c,d,extra]=process.argv.slice(2);
if(cmd==='--read'){
 assert(a&&b&&c&&!d&&!extra);
 console.log(JSON.stringify(await readDiskArchive(path.resolve(a),ids(b,c))));
}else{
 assert(cmd==='run'&&a&&b&&c&&d&&!extra,
  'usage: archived_optuna_old_ci.mjs run FIXED_INPUTS FIXED_LOADER PUBLIC_MEDIA NEW_OUT');
 await run(...[a,b,c,d].map(p=>path.resolve(p)));
}
