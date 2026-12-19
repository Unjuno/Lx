// One original Cu EMT guest with public v59 native bytes and local v68+LXDIR I/O.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {createHash,randomBytes} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {readDiskArchive} from '../../legacy-numpy-scipy-pandas/archive_smoke.mjs';
import {admitAseSnapshot,checkAseReadOnlyShim,directoryPin,projectPin} from './ase_lxdir_gate.mjs';
import {verifyAseCu} from './verify_ase_cu.mjs';

const here=fileURLToPath(new URL('.',import.meta.url));
const self=fileURLToPath(import.meta.url);
const sha=data=>createHash('sha256').update(data).digest('hex');
const gitBlob=data=>createHash('sha1').update('blob '+data.length+'\0').update(data).digest('hex');
const fuel=650_000_000;
const stableLoader='e53acaab2afee0e08755fb7eaad051e072429b76';
const loaderSha='80790cfd05a6bd66d665787b1afb60f4f3a2645f6832e7b0e3b70dea5338ad9b';
const bootstrapSha='7740133212378ffc2433eb6a2f1c519df77b9b8e71aaf61773cd947a7fa11e80';
const native=[44_926_129,'03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652'];
const stdlib=[33_388_683,'7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3'];
const fonts=[9_647_776,'4e7ca73111eb681e91889c923f5d646ea33d91a7356d8c3564e24522eadb8776'];
const gatePin=[7862,'de2977f08b88a1d5a9edd1545e2ad774ebebd6ec36dfc0265d5cd42669fc0a33'];
const plotSpecGitBlob='bf6cc67d6f3e16b344b537d8bb426338384c8d94';
const shimHash='699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9';
const runtimeBuild=sha(JSON.stringify([stableLoader,loaderSha,gatePin,bootstrapSha,native,stdlib,fonts,plotSpecGitBlob,shimHash]));

function read(file,cap) {
 const st=fs.lstatSync(file);
 assert(st.isFile() && st.size>0 && st.size<=cap, 'local regular file size limit');
 const data=fs.readFileSync(file);
 assert.equal(data.length,st.size,'local test input changed');
 return data;
}
function pinned(file,[size,digest]) {
 const data=read(file,size);
 assert.equal(data.length,size,'fixed media length');
 assert.equal(sha(data),digest,'fixed media SHA');
 return data;
}
function save(file,record) {
 const raw=record instanceof Uint8Array ? record : Buffer.from(JSON.stringify(record)+'\n');
 fs.writeFileSync(file,raw,{flag:'wx',mode:0o600});
}
function pins(job,attempt) {
 assert(/^[0-9a-f]{32}$/.test(job) && /^[0-9a-f]{32}$/.test(attempt));
 return {job_id:job,expected_attempt_id:attempt,expected_runtime_build:runtimeBuild};
}
function readChild(dir,id) {
 const r=spawnSync(process.execPath,[self,'--read',dir,id.job_id,id.expected_attempt_id],
                   {encoding:'utf8',timeout:5000,maxBuffer:16_384});
 if(r.error)throw r.error;
 assert.equal(r.status,0,r.stderr.slice(0,1000));
 return JSON.parse(r.stdout);
}
function mediaInputs(media) {
 const wasm=pinned(path.join(media,'python315-metered.wasm'),native);
 const zip=pinned(path.join(media,'python.zip'),stdlib);
 const plots=pinned(path.join(media,'plot-assets.bin'),fonts);
 const source=read(path.join(here,'../../../../recovery/v59/source/fixtures/site-wasi/runtime-archive.json'),200_000);
 assert.equal(gitBlob(source),plotSpecGitBlob,'v59 plot index');
 const shim=path.join(media,'shim','dist');
 const names=fs.readdirSync(shim).sort();
 assert.equal(names.length,9);
 assert(names.every(s=>/^[A-Za-z0-9_.-]+$/.test(s) && !['.','..'].includes(s)));
 const components=names.map(name=>[name,read(path.join(shim,name),65_536)]);
 assert.equal(sha(JSON.stringify(components.map(([n,data])=>[n,sha(data)]))),shimHash,'shim bytes');
 const pkg=pinned(path.join(media,'shim','package.json'),[1373,
  '4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c']);
 return {wasm,zip,plots,table:JSON.parse(source).paths,components,pkg};
}

async function fresh(prepared,media,output) {
 const code=pinned(path.join(here,'ase_project_bootstrap.py'),[905,bootstrapSha]).toString('utf8');
 const directory=pinned(path.join(prepared,'ase.lxd'),directoryPin);
 const project=pinned(path.join(prepared,'project.zip'),projectPin);
 const options={fuel,aseCiDirectoryBytes:directory,projectFiles:[{name:'project.zip',data:project}]};
 const loader=read(path.join(prepared,'ase-ci-runtime.mjs'),12_000);
 assert.equal(sha(loader),loaderSha,'v68-based local CI candidate loader');
 const gateCode=pinned(path.join(here,'ase_lxdir_gate.mjs'),gatePin);
 admitAseSnapshot(code,options);  // Reject changes before compile/instantiate.
 const m=mediaInputs(media);
 const p=pins(randomBytes(16).toString('hex'),randomBytes(16).toString('hex'));
 fs.mkdirSync(output,{mode:0o700});
 const stage=path.join(output,'loader');
 fs.mkdirSync(path.join(stage,'shim','dist'),{recursive:true,mode:0o700});
 for(const [name,data] of m.components)save(path.join(stage,'shim','dist',name),data);
 save(path.join(stage,'shim','package.json'),m.pkg);
 save(path.join(stage,'ase_lxdir_gate.mjs'),gateCode);
 const loaderPath=path.join(stage,'ase-ci-runtime.mjs');
 save(loaderPath,loader);
 checkAseReadOnlyShim(await import(pathToFileURL(path.join(stage,'shim','dist','index.js'))));
 const {createWasiRunner}=await import(pathToFileURL(loaderPath));
 const instantiate=createWasiRunner(new WebAssembly.Module(m.wasm),m.zip,m.plots,m.table);
 // Exactly one invocation; a missing runtime symbol, trap or bad result stops.
 const t=instantiate(code,options);
 assert.equal(t.exit_code,0,String(t.stderr).slice(0,1000));
 assert.equal(t.termination,null);
 assert.equal(t.stderr,'');
 assert.equal(t.stdout_truncated,false);
 assert.equal(t.stderr_truncated,false);
 assert.equal(t.stdout_total_bytes,Buffer.byteLength(t.stdout));
 assert(Number.isInteger(t.fuel_used)&&t.fuel_used>0&&t.fuel_used<=fuel);
 const hash=sha(t.stdout);
 save(path.join(output,'archive.json'),{job_id:p.job_id,attempt_id:p.expected_attempt_id,
  runtime_build:runtimeBuild,state:'succeeded',execution_stop_observed:true,
  result:{stdout:t.stdout,stdout_sha256:hash,project_sha256:projectPin[1],
   directory_sha256:directoryPin[1],exit_code:0,fuel_used:t.fuel_used}});
 const reads=[1,2].map(n=>{
  const copy=readChild(output,p);
  assert.equal(copy.evidence_schema,'lx.archived-result/v1');
  assert.equal(copy.read_source,'retained_archive');
  assert.equal(copy.job_id,p.job_id);
  assert.equal(copy.attempt_id,p.expected_attempt_id);
  assert.equal(copy.runtime_build,runtimeBuild);
  assert.equal(copy.execution_stop_observed,true);
  assert.equal(copy.result.project_sha256,projectPin[1]);
  assert.equal(copy.result.directory_sha256,directoryPin[1]);
  assert.equal(copy.result.exit_code,0);
  assert.equal(copy.result.stdout_sha256,hash);
  assert.equal(sha(copy.result.stdout),hash);
  save(path.join(output,'read-'+n+'.json'),copy);
  return copy;
 });
 assert.deepEqual(reads[0],reads[1]);
 const result=verifyAseCu(reads[1].result.stdout);
 const missing=path.join(output,'missing');
 fs.mkdirSync(missing,{mode:0o700});
 assert.deepEqual(readChild(missing,p),{code:'archive_result_not_found',safe_to_retry:false});
 assert.deepEqual(fs.readdirSync(missing),[]);
 const witness={schema:'lx.ci-ase-directory/v1',case:'ase',original_inputs:{lattice_A:3.6,symbol:'Cu',cubic:true},
  mode:'public-v59-native-v68-derived-local-ci-loader',wasm_sha256:native[1],python_zip_sha256:stdlib[1],
  baseline_v68_loader_git_blob:stableLoader,ci_loader_sha256:loaderSha,
  ci_gate_sha256:gatePin[1],bootstrap_sha256:bootstrapSha,readonly_mount_check_in_guest:true,
  readonly_open_passed:true,write_and_readwrite_opens_denied:true,
  project_sha256:projectPin[1],directory_sha256:directoryPin[1],job_id:p.job_id,attempt_id:p.expected_attempt_id,
  stdout_sha256:hash,stdout_bytes:Buffer.byteLength(t.stdout),fuel_used:t.fuel_used,
  same_attempt_archive_reads:2,archive_scope:'local-disk-support-adapter',
  named_fd_tested:false,sites_calls:0,fresh_wasi_executions:1,result};
 save(path.join(output,'evidence.json'),witness);
 console.log(JSON.stringify(witness));
}

const [cmd,first,second,third,extra]=process.argv.slice(2);
if(cmd==='--read') {
 assert(first&&second&&third&&!extra);
 console.log(JSON.stringify(await readDiskArchive(path.resolve(first),pins(second,third))));
} else {
 assert(cmd==='run'&&first&&second&&third&&!extra,
  'usage: archived_ase_ci.mjs run PREPARED PUBLIC_V59 NEW_OUTPUT');
 await fresh(path.resolve(first),path.resolve(second),path.resolve(third));
}
