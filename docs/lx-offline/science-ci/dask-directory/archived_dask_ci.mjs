// One exact old Dask array reduction in a documented local LX CI variant.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {createHash,randomBytes} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {readDiskArchive} from '../../legacy-numpy-scipy-pandas/archive_smoke.mjs';
import {admitDaskSnapshot,bootPin,capsuleSchema,checkDaskShim,mediaPins} from './dask_mount.mjs';
import {verifyDaskFixed} from './verify_dask_fixed.mjs';

const here=fileURLToPath(new URL('.',import.meta.url)), self=fileURLToPath(import.meta.url);
const hash=b=>createHash('sha256').update(b).digest('hex');
const blob=b=>createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
const fuel=650_000_000, baseline='e53acaab2afee0e08755fb7eaad051e072429b76';
const wasm=[44926129,'03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652'];
const python=[33388683,'7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3'];
const fonts=[9647776,'4e7ca73111eb681e91889c923f5d646ea33d91a7356d8c3564e24522eadb8776'];
const loaderPin=[9795,'bc3be912c4310c9295972ec198deafeee2cc3d61cc5b1e6a0586d56a7b377938'];
const gatePin=[7219,'8efdecc51d71bb5d61f9c4e459104ceb96740ad4f796c1456196c0be79bcf9a5'];
const shimInventory='699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9';
const plotTableBlob='bf6cc67d6f3e16b344b537d8bb426338384c8d94';
const artifactSha=Object.fromEntries(Object.entries(mediaPins).map(([key,[,sha]])=>[key,sha]));
const runtimeBuild=hash(JSON.stringify([baseline,wasm,python,fonts,loaderPin,gatePin,bootPin,shimInventory,plotTableBlob]));

function read(file,maximum){
 const s=fs.lstatSync(file);
 assert(s.isFile()&&s.size>0&&s.size<=maximum,'fixed input type/size');
 const bytes=fs.readFileSync(file);
 assert.equal(bytes.length,s.size,'local input size changed');
 return bytes;
}
function pinned(file,[size,expected]){
 const bytes=read(file,size);
 assert.equal(bytes.length,size,'fixed size');
 assert.equal(hash(bytes),expected,'fixed bytes');
 return bytes;
}
function save(file,value){
 const b=value instanceof Uint8Array?value:Buffer.from(JSON.stringify(value)+'\n');
 fs.writeFileSync(file,b,{flag:'wx',mode:0o600});
}
function ids(job,attempt){
 assert(/^[0-9a-f]{32}$/.test(job)&&/^[0-9a-f]{32}$/.test(attempt));
 return {job_id:job,expected_attempt_id:attempt,expected_runtime_build:runtimeBuild};
}
function separateRead(output,id){
 const r=spawnSync(process.execPath,[self,'--read',output,id.job_id,id.expected_attempt_id],
                   {encoding:'utf8',timeout:5000,maxBuffer:16_384});
 if(r.error)throw r.error;
 assert.equal(r.status,0,r.stderr.slice(0,1000));
 return JSON.parse(r.stdout);
}
function v59Media(p){
 const shim=path.join(p,'shim','dist');
 const names=fs.readdirSync(shim).sort();
 assert.equal(names.length,9,'fixed shim inventory length');
 const scripts=names.map(n=>{
  assert(/^[A-Za-z0-9_.-]+$/.test(n)&&!['.','..'].includes(n));
  return [n,read(path.join(shim,n),65_536)];
 });
 assert.equal(hash(JSON.stringify(scripts.map(([n,b])=>[n,hash(b)]))),shimInventory,'fixed shim inventory');
 const pkg=pinned(path.join(p,'shim','package.json'),[1373,
  '4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c']);
 const desc=read(path.join(here,'../../../../recovery/v59/source/fixtures/site-wasi/runtime-archive.json'),200_000);
 assert.equal(blob(desc),plotTableBlob);
 return {code:pinned(path.join(p,'python315-metered.wasm'),wasm),
  zip:pinned(path.join(p,'python.zip'),python),plots:pinned(path.join(p,'plot-assets.bin'),fonts),
  plotTable:JSON.parse(desc).paths,pkg,scripts};
}
async function fresh(prepared,generated,media,output){
 const names={project:'project',directory:'directory_dependency',
              dependencyA:'small_dependency_a',dependencyB:'small_dependency_b'};
 const daskFixture={schema:capsuleSchema};
 for(const [k,name]of Object.entries(names))daskFixture[k]=pinned(path.join(prepared,name+'.bin'),mediaPins[k]);
 const opts={fuel,daskFixture};
 const code=pinned(path.join(here,'dask_project_bootstrap.py'),bootPin).toString('utf8');
 // Keep the sealed input contract and all media checks before execution.
 admitDaskSnapshot(code,opts);
 const loader=pinned(path.join(generated,'dask-ci-runtime.mjs'),loaderPin);
 const gate=pinned(path.join(here,'dask_mount.mjs'),gatePin);
 const mediaV59=v59Media(media);
 const id=ids(randomBytes(16).toString('hex'),randomBytes(16).toString('hex'));
 fs.mkdirSync(output,{mode:0o700});
 const stage=path.join(output,'runtime');
 fs.mkdirSync(path.join(stage,'shim','dist'),{recursive:true,mode:0o700});
 save(path.join(stage,'shim','package.json'),mediaV59.pkg);
 for(const [n,b]of mediaV59.scripts)save(path.join(stage,'shim','dist',n),b);
 save(path.join(stage,'dask-ci-runtime.mjs'),loader);
 save(path.join(stage,'dask_mount.mjs'),gate);
 // The actual AOT shim read and rejection checks, without any guest.
 checkDaskShim(await import(pathToFileURL(path.join(stage,'shim','dist','index.js'))));
 const {createWasiRunner}=await import(pathToFileURL(path.join(stage,'dask-ci-runtime.mjs')));
 const run=createWasiRunner(new WebAssembly.Module(mediaV59.code),mediaV59.zip,mediaV59.plots,mediaV59.plotTable);
 // A single fresh scientific attempt. Never substitute a historical stdout.
 const terminal=run(code,opts);
 assert.equal(terminal.exit_code,0,String(terminal.stderr).slice(0,1000));
 assert.equal(terminal.termination,null);
 assert.equal(terminal.stderr,'');
 assert.equal(terminal.stdout_truncated,false);
 assert.equal(terminal.stderr_truncated,false);
 assert.equal(terminal.stdout_total_bytes,Buffer.byteLength(terminal.stdout));
 assert(Number.isInteger(terminal.fuel_used)&&terminal.fuel_used>0&&terminal.fuel_used<=fuel);
 const stdoutSha=hash(terminal.stdout);
 save(path.join(output,'archive.json'),{job_id:id.job_id,attempt_id:id.expected_attempt_id,
  runtime_build:runtimeBuild,state:'succeeded',execution_stop_observed:true,
  result:{stdout:terminal.stdout,stdout_sha256:stdoutSha,artifact_sha256:artifactSha,
          exit_code:0,fuel_used:terminal.fuel_used}});
 const reads=[1,2].map(i=>{
  const r=separateRead(output,id);
  assert.equal(r.evidence_schema,'lx.archived-result/v1');
  assert.equal(r.read_source,'retained_archive');
  assert.equal(r.job_id,id.job_id);
  assert.equal(r.attempt_id,id.expected_attempt_id);
  assert.equal(r.runtime_build,runtimeBuild);
  assert.equal(r.execution_stop_observed,true);
  assert.equal(r.result.exit_code,0);
  assert.deepEqual(r.result.artifact_sha256,artifactSha);
  assert.equal(r.result.stdout_sha256,stdoutSha);
  assert.equal(hash(r.result.stdout),stdoutSha);
  save(path.join(output,'read-'+i+'.json'),r);
  return r;
 });
 assert.deepEqual(reads[0],reads[1]);
 const checked=verifyDaskFixed(reads[1].result.stdout);
 const missing=path.join(output,'missing');
 fs.mkdirSync(missing,{mode:0o700});
 assert.deepEqual(separateRead(missing,id),{code:'archive_result_not_found',safe_to_retry:false});
 assert.deepEqual(fs.readdirSync(missing),[]);
 const evidence={schema:'lx.ci-dask-fixed/v1',case:'dask',mode:'public-v59-native-v68-derived-dask-only-local-ci',
  original_configuration:{records:100000,requested_chunk:8192,dtype:'int64',scheduler:'synchronous'},
  original_dask:'2025.5.1',old_linux_numpy:'2.2.6',wasi_numpy:'2.5.4',
  baseline_v68_loader_git_blob:baseline,ci_loader_sha256:loaderPin[1],ci_gate_sha256:gatePin[1],
  wasm_sha256:wasm[1],python_zip_sha256:python[1],bootstrap_sha256:bootPin[1],artifact_sha256:artifactSha,
  readonly_open_passed:true,write_and_readwrite_opens_denied:true,
  job_id:id.job_id,attempt_id:id.expected_attempt_id,stdout_sha256:stdoutSha,
  fuel_used:terminal.fuel_used,archive_scope:'local-disk-support-adapter',
  fresh_wasi_executions:1,same_attempt_archive_reads:2,named_fd_tested:false,sites_calls:0,result:checked};
 save(path.join(output,'evidence.json'),evidence);
 console.log(JSON.stringify(evidence));
}
const [cmd,a,b,c,d,extra]=process.argv.slice(2);
if(cmd==='--read'){
 assert(a&&b&&c&&!d&&!extra);
 console.log(JSON.stringify(await readDiskArchive(path.resolve(a),ids(b,c))));
}else{
 assert(cmd==='run'&&a&&b&&c&&d&&!extra,
  'usage: archived_dask_ci.mjs run FIXED_INPUTS FIXED_LOADER PUBLIC_V59 NEW_OUT');
 await fresh(...[a,b,c,d].map(p=>path.resolve(p)));
}
