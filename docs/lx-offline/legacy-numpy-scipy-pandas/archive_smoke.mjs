/** Executable offline smoke for the fixed public LX scientific Project. */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { attachArchivedResult, ARCHIVED_RESULT_NAME } from '../../../sites/l1/support/archive-readback/archive-readback.mjs';
const here = fileURLToPath(new URL('.', import.meta.url));
const self = fileURLToPath(import.meta.url);
const hash = b => createHash('sha256').update(b).digest('hex');
const project = '0666e8abfd6e47612e336355d1ae6687899b5bd1c572d9a3f7ab9f1e9b1df4a2';
const input = 'c3cb58b3f8db4cdd00280a6448ed94600283f376c11e4dbccc024e7654b120ed';
const saved = '028b3221c8bd8f81ee4dde584c0421f720cfde4e3ca3a928ed13ef2319ec93c1';
const launch = 'd601237e12a652d6c0e2cd9d7b77e7e1c2b569ec493ece7af867d9cc3e4b2946';
const entry = 'lx_integration_entry', fuel = 650_000_000;
const modes = ['published-wasi-readback', 'native-run', 'public-v59-wasi-run'];
const mediaPins = {
  'python315-metered.wasm': [44_926_129, '03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652'],
  'python.zip': [33_388_683, '7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3'],
  'plot-assets.bin': [9_647_776, '4e7ca73111eb681e91889c923f5d646ea33d91a7356d8c3564e24522eadb8776'],
  'site-wasi-runtime.mjs': [6570, '4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5'],
  'shim/package.json': [1373, '4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c'],
};
function read(file, cap) {
  const stat = fs.lstatSync(file);
  assert(stat.isFile() && stat.size > 0 && stat.size <= cap, 'local input bounds');
  const data = fs.readFileSync(file);
  assert.equal(data.length, stat.size, 'local input changed');
  return data;
}
const json = file => JSON.parse(read(file, 16_384));
function save(file, record) {
  fs.writeFileSync(file, JSON.stringify(record) + '\n', {flag:'wx',mode:0o600});
}
function run(cmd,args) {
  const r = spawnSync(cmd,args,{encoding:'utf8',timeout:30_000,maxBuffer:65_536,
    env:{...process.env,OPENBLAS_NUM_THREADS:'1',OMP_NUM_THREADS:'1'}});
  if (r.error) throw r.error;
  assert.equal(r.status,0,r.stderr.slice(0,1000));
  return r.stdout;
}
function identity(mode) {
  assert(modes.includes(mode), 'unknown mode');
  const tag = name => hash('lx/archive-ci/v1:'+mode+':'+project+':'+name);
  return {job_id:tag('job').slice(0,32),expected_attempt_id:tag('attempt').slice(0,32),
    expected_runtime_build:tag('local-build')};
}
export async function readDiskArchive(dir,args) {
  let diskReads=0, ordinaryCalls=0;
  const api=attachArchivedResult({
    tools: [],
    callTool() { ordinaryCalls++; throw new Error('unexpected non-archive route'); },
    readArchivedTerminal(job) {
      assert.equal(job,args.job_id); diskReads++;
      try { return json(path.join(dir,'archive.json')); }
      catch (e) { if(e.code==='ENOENT') return null; throw e; }
    }
  });
  const receipt=await api.callTool(ARCHIVED_RESULT_NAME,args);
  assert.equal(diskReads,1);
  assert.equal(ordinaryCalls,0);
  return receipt;
}
export async function openPublicV59(material) {
  assert(material,'fresh WASI requires verified public v59 media');
  const fixed={};
  for (const [name,[length,digest]] of Object.entries(mediaPins)) {
    const b=read(path.join(material,name),length);
    assert.equal(b.length,length,name);
    assert.equal(hash(b),digest,name);
    fixed[name]=b;
  }
  const shim=path.join(material,'shim','dist');
  const inventory=fs.readdirSync(shim).sort().map(name=>[name,hash(read(path.join(shim,name),65_536))]);
  assert.equal(hash(JSON.stringify(inventory)), '699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9');
  const archiveSpec=read(path.join(here,'../../../recovery/v59/source/fixtures/site-wasi/runtime-archive.json'),200_000);
  // Match the published immutable Git blob; the media themselves use SHA-256.
  const blob = Buffer.concat([Buffer.from('blob '+archiveSpec.length+'\0'),archiveSpec]);
  assert.equal(createHash('sha1').update(blob).digest('hex'),'bf6cc67d6f3e16b344b537d8bb426338384c8d94');
  const {createWasiRunner}=await import(pathToFileURL(path.join(material,'site-wasi-runtime.mjs')));
  const wasi=createWasiRunner(new WebAssembly.Module(fixed['python315-metered.wasm']),
    fixed['python.zip'],fixed['plot-assets.bin'],JSON.parse(archiveSpec).paths);
  return wasi;
}
async function produce(mode, bundle, material) {
  if (mode==='published-wasi-readback') {
    const w=json(path.join(here,'local-evidence.json')).public_v59_local;
    assert.equal(w.local_guest_returned_normally,true);
    assert.equal(w.certificate.instances,1);
    assert.equal(w.certificate.project_id,project);
    assert.equal(w.certificate.source_sha256,launch);
    assert.equal(w.certificate.stdout_sha256,saved);
    assert.equal(hash(w.terminal.stdout),saved);
    assert.equal(w.terminal.stderr_bytes,0);
    return [{...w.terminal,stderr:'',fuel_used:w.certificate.fuel_used},0,'published-v59-capture'];
  }
  if (mode==='native-run') {
    const h=JSON.parse(run('python3',['-IB',path.join(here,'test_host_entry.py')]));
    assert.equal(h.project_id,project);
    assert.equal(h.project_bytes,4346);
    assert.equal(h.stdout_sha256,hash(h.stdout));
    assert.equal(h.negative_checks,16);
    return [{stdout:h.stdout,stderr:'',exit_code:0,termination:null,fuel_used:null},1,'native-CPython'];
  }
  const {l1ProjectProgram}=await import('../../../project-bundle.mjs');
  const code=l1ProjectProgram({entry_module:entry,argv:[]});
  assert.equal(hash(code),launch,'unexpected public launcher');
  const wasi=await openPublicV59(material);
  return [wasi(code,{fuel,projectFiles:[{name:'project.zip',data:bundle}]}),1,'fresh-public-v59-WASI'];
}
async function smoke(mode,dir,material) {
  const ids=identity(mode);
  fs.mkdirSync(dir,{mode:0o700});
  const m=JSON.parse(run('python3',['-IB',path.join(here,'project_tool.py'),'prepare',
    path.join(here,'example.json'),path.join(dir,'project'),'--request-id','lx-archive-smoke-fixture',
    '--runtime-build',ids.expected_runtime_build]));
  assert.equal(m.project_id,project);
  assert.equal(m.input_sha256,input);
  const bundle=read(path.join(dir,'project','project.zip'),4346);
  assert.equal(bundle.length,4346);
  assert.equal(hash(bundle),project);
  const [t,count,provenance]=await produce(mode,bundle,material);
  assert.equal(t.termination,null);
  assert.equal(t.exit_code,0);
  assert.equal(t.stderr,'');
  assert(t.stdout.endsWith('\n')&&Buffer.byteLength(t.stdout)<4000);
  if(mode!=='native-run') assert(Number.isInteger(t.fuel_used)&&t.fuel_used>0&&t.fuel_used<=fuel);
  const result={project_id:project,input_sha256:input,stdout:t.stdout,stdout_sha256:hash(t.stdout),
    stdout_truncated:false,stderr:'',stderr_truncated:false,exit_code:0,fuel_used:t.fuel_used,provenance};
  save(path.join(dir,'archive.json'),{job_id:ids.job_id,attempt_id:ids.expected_attempt_id,
    runtime_build:ids.expected_runtime_build,state:'succeeded',execution_stop_observed:true,result});
  for (const name of ['read-1.json','read-2.json']) {
    // Separate process, no live value, no execution or ordinary-result fallback.
    const record=JSON.parse(run(process.execPath,[self,'--read',mode,dir]));
    assert.equal(record.read_source,'retained_archive');
    save(path.join(dir,name),record);
  }
  const absent=path.join(dir,'missing');
  fs.mkdirSync(absent,{mode:0o700});
  assert.deepEqual(JSON.parse(run(process.execPath,[self,'--read',mode,absent])),
    {code:'archive_result_not_found',safe_to_retry:false});
  assert.deepEqual(fs.readdirSync(absent),[]);
  save(path.join(dir,'scope.json'),{schema:'lx.archive-smoke-scope/v1',mode,
    local_execution_count:count,physical_hosted_archive:false,sites_calls:0,negative_missing_archive:true,
    producer_stdout_sha256:result.stdout_sha256});
}
if(process.argv[1]&&path.resolve(process.argv[1])===self) {
const [mode,dir,material,extra]=process.argv.slice(2);
if(mode==='--read') {
  assert(dir&&material&&!extra);
  console.log(JSON.stringify(await readDiskArchive(path.resolve(material),identity(dir))));
} else {
  assert(dir&&!extra&&(mode==='public-v59-wasi-run'?material:!material),
    'usage: archive_smoke.mjs MODE NEW_DIRECTORY [FIXED_V59_MEDIA]');
  await smoke(mode,path.resolve(dir),material&&path.resolve(material));
}
}
