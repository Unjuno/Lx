/** One genuine original Control step, using only the ordinary v59 Project mounts. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {createHash,randomBytes} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {openPublicV59,readDiskArchive} from '../../legacy-numpy-scipy-pandas/archive_smoke.mjs';

const here=fileURLToPath(new URL('.',import.meta.url)),self=fileURLToPath(import.meta.url);
const sha=b=>createHash('sha256').update(b).digest('hex');
const project=[141767,'769cd57fc08b2e9440802482657263f7bc626a4acb37580bd21395c3146e45ba'];
const depends=[243459,'fd0ce24143f86bac3dc04bfa1a66b4e160e727ede36ff31a6a67cf9c9aa92267'];
const launcher=[2453,'907fc0f0eb249599aa46d37bf3b7b6620d5c1d7afbf79eac7d19e1d7b4845df5'];
const wasmSha='03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652';
const pythonSha='7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3';
const loaderSha='4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5';
const oracleSha='07dbfa5f36fd8acd17570cf6298b5f5a4267f6e38cb2b5f7f0a243fac5a1eec7';
const runtime=sha(JSON.stringify([project,depends,launcher,wasmSha,pythonSha,loaderSha]));
const fuel=650_000_000;

function read(file,cap){
 const s=fs.lstatSync(file);
 assert(s.isFile()&&s.size>0&&s.size<=cap,'fixed local input type and cap');
 const b=fs.readFileSync(file);
 assert.equal(b.length,s.size,'local input changed');
 return b;
}
function verify(file,[size,digest]){
 const b=read(file,size);
 assert.equal(b.length,size);
 assert.equal(sha(b),digest);
 return b;
}
function ids(job,attempt){
 assert(/^[0-9a-f]{32}$/.test(job)&&/^[0-9a-f]{32}$/.test(attempt));
 return {job_id:job,expected_attempt_id:attempt,expected_runtime_build:runtime};
}
function save(file,o){fs.writeFileSync(file,JSON.stringify(o)+'\n',{flag:'wx',mode:0o600});}
function child(binary,args,input){
 const p=spawnSync(binary,args,{input,encoding:'utf8',timeout:8000,maxBuffer:16_384});
 if(p.error)throw p.error;
 assert.equal(p.status,0,p.stderr.slice(0,1000));
 return JSON.parse(p.stdout);
}
function reread(dir,id){
 return child(process.execPath,[self,'--read',dir,id.job_id,id.expected_attempt_id]);
}
async function run(projectPath,depPath,media,output){
 const fixed=verify(projectPath,project),sidecar=verify(depPath,depends);
 const code=verify(path.join(here,'guest.py'),launcher).toString('utf8');
 const runWasi=await openPublicV59(media);
 const id=ids(randomBytes(16).toString('hex'),randomBytes(16).toString('hex'));
 fs.mkdirSync(output,{mode:0o700});
 // This is the sole scientific invocation. No fallback or synthetic output.
 const t=runWasi(code,{fuel,projectFiles:[
  {name:'project.zip',data:fixed},{name:'dependencies.zip',data:sidecar},
 ]});
 assert.equal(t.exit_code,0,String(t.stderr).slice(0,1000));
 assert.equal(t.termination,null);
 assert.equal(t.stderr,'');
 assert(t.stdout.endsWith('\n')&&Buffer.byteLength(t.stdout)<4000,'not a complete v59 result');
 assert(Number.isInteger(t.fuel_used)&&t.fuel_used>0&&t.fuel_used<=fuel);
 const digest=sha(t.stdout);
 save(path.join(output,'archive.json'),{job_id:id.job_id,attempt_id:id.expected_attempt_id,
  runtime_build:runtime,state:'succeeded',execution_stop_observed:true,
  result:{stdout:t.stdout,stdout_sha256:digest,project_sha256:project[1],
          scipy_sidecar_sha256:depends[1],exit_code:0,fuel_used:t.fuel_used}});
 const reads=[1,2].map(n=>{
  const result=reread(output,id);
  assert.equal(result.evidence_schema,'lx.archived-result/v1');
  assert.equal(result.read_source,'retained_archive');
  assert.equal(result.job_id,id.job_id); assert.equal(result.attempt_id,id.expected_attempt_id);
  assert.equal(result.runtime_build,runtime); assert.equal(result.execution_stop_observed,true);
  assert.equal(result.result.exit_code,0);
  assert.equal(result.result.project_sha256,project[1]); assert.equal(result.result.scipy_sidecar_sha256,depends[1]);
  assert.equal(result.result.stdout_sha256,digest); assert.equal(sha(result.result.stdout),digest);
  save(path.join(output,'read-'+n+'.json'),result);
  return result;
 });
 assert.deepEqual(reads[0],reads[1]);
 const oracle=fileURLToPath(new URL('../../legacy-control-step/verify_stdout.py',import.meta.url));
 assert.equal(sha(read(oracle,4096)),oracleSha);
 const result=child('python3',['-SIB',oracle],Buffer.from(reads[1].result.stdout));
 const versions=JSON.parse(reads[1].result.stdout);
 assert.equal(versions.numpy,'2.5.4');assert.equal(versions.scipy,'1.18.1');
 assert.equal(versions.control,'0.10.2');assert.equal(result.points,101);
 const missing=path.join(output,'missing');
 fs.mkdirSync(missing,{mode:0o700});
 assert.deepEqual(reread(missing,id),{code:'archive_result_not_found',safe_to_retry:false});
 assert.deepEqual(fs.readdirSync(missing),[]);
 const evidence={schema:'lx.ci-control-old-step/v1',case:'control',mode:'public-v59-ordinary-two-zip-project',
  native_wasm_sha256:wasmSha,python_zip_sha256:pythonSha,v59_loader_sha256:loaderSha,
  project_sha256:project[1],sidecar_sha256:depends[1],original_controls:{
   numerator:[1],denominator:[1,1],t_span:[0,5],points:101},
  python_control:'0.10.2',numpy:versions.numpy,scipy:versions.scipy,
  profiled_true_tf2ss_calls:1,profiled_true_expm_3x3_calls:1,profiled_native_matrix_exponential_calls:1,fitpack_dierckx_loaded:false,
  job_id:id.job_id,attempt_id:id.expected_attempt_id,stdout_sha256:digest,fuel_used:t.fuel_used,
  fresh_wasi_executions:1,same_attempt_archive_reads:2,archive_scope:'local-disk-support-adapter',
  named_fd_tested:false,sites_calls:0,result};
 save(path.join(output,'evidence.json'),evidence);
 console.log(JSON.stringify(evidence));
}
const [cmd,a,b,c,d,extra]=process.argv.slice(2);
if(cmd==='--read'){
 assert(a&&b&&c&&!d&&!extra);
 console.log(JSON.stringify(await readDiskArchive(path.resolve(a),ids(b,c))));
}else{
 assert(cmd==='run'&&a&&b&&c&&d&&!extra,
  'usage: archived_control_ci.mjs run FIXED_PROJECT FIXED_TF2SS_ZIP PUBLIC_V59 NEW_DIRECTORY');
 await run(...[a,b,c,d].map(p=>path.resolve(p)));
}
