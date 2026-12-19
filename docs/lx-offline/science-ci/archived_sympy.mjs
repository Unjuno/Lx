/** Fixed original SymPy integral; CI filesystem readback, not an LX named FD. */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { openPublicV59, readDiskArchive } from '../legacy-numpy-scipy-pandas/archive_smoke.mjs';

const self = fileURLToPath(import.meta.url);
const example = fileURLToPath(new URL('../../../sites/l1/examples/sympy-rational-integral/', import.meta.url));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const caseID = 'sympy';
const sourceSHA = '4f0ca86c7e03df4d001f1e526c9aa94166f57d5b7fc136f5652c0900b808e035';
const inputSHA = '92c4ce33149f5afb5859730e11865b9b8913e1b7fd8ef34cd86bc2e8a5901af3';
const outputSHA = '59a063c1d715a9243913ef6e4636f4a27f50907928aa3a747ee7033f28147652';
const oracleSHA = '059da8075f09d40d355868be1e698c6e317819bc7dc09cdabe60c1ca61a085e8';
const inputPath = path.join(example, 'fixtures', 'legacy.json');
const oracle = path.join(example, 'verify_integral.py');
const fuel = 650_000_000;
function pin(relative, length, digest) {
  const f = path.join(example, relative), info = fs.lstatSync(f);
  assert(info.isFile() && info.size === length, relative);
  const b = fs.readFileSync(f);
  assert.equal(hash(b), digest, relative);
  return b;
}
function run(executable, args, input) {
  const p=spawnSync(executable, args, {input, encoding:'utf8', timeout:25_000, maxBuffer:32_768});
  if(p.error) throw p.error;
  assert.equal(p.status,0,p.stderr.slice(0,1000));
  assert.equal(p.stderr,'');
  return p.stdout;
}
const save = (file,data) => fs.writeFileSync(file,JSON.stringify(data)+'\n',{mode:0o600,flag:'wx'});
function identity(mode) {
  assert(['native','public-v59-wasi'].includes(mode));
  const id = s => hash('lx/ci-formula-readback/v1:'+caseID+':'+mode+':'+inputSHA+':'+s);
  return {job_id:id('job').slice(0,32), expected_attempt_id:id('attempt').slice(0,32),
    expected_runtime_build:id('local-build')};
}
function program() {
  const raw=pin('fixtures/legacy.json',106,inputSHA);
  const source=pin('lx_sympy_integral.py',4546,sourceSHA);
  // Use the unchanged compute() from the main fixture. Only its output transport
  // changes: canonical bytes go through stdout instead of an L1 named FD.
  return [
    'import base64,json,sys',
    'ns={"__name__":"lx_sympy_integral"}',
    'exec(compile(base64.b64decode("'+source.toString('base64')+'"),"lx_sympy_integral.py","exec"),ns)',
    'data=base64.b64decode("'+raw.toString('base64')+'")',
    'out=ns["compute"](data)',
    'sys.stdout.buffer.write((json.dumps(out,sort_keys=True,separators=(",",":"),allow_nan=False)+"\\n").encode("ascii"))',
  ].join('\n')+'\n';
}
async function smoke(mode,dir,media) {
  const id=identity(mode), code=program();
  fs.mkdirSync(dir,{mode:0o700});
  let terminal;
  if(mode==='public-v59-wasi') {
    const wasi=await openPublicV59(media);
    terminal=wasi(code,{fuel});
    assert(Number.isInteger(terminal.fuel_used)&&terminal.fuel_used>0&&terminal.fuel_used<=fuel);
  } else {
    assert.equal(mode,'native');
    terminal={stdout:run('python3',['-IB','-c',code]),stderr:'',termination:null,exit_code:0,fuel_used:null};
  }
  assert.equal(terminal.termination,null);
  assert.equal(terminal.exit_code,0);
  assert.equal(terminal.stderr,'');
  assert.equal(Buffer.byteLength(terminal.stdout),147);
  assert.equal(hash(terminal.stdout),outputSHA);
  save(path.join(dir,'archive.json'),{job_id:id.job_id,attempt_id:id.expected_attempt_id,
    runtime_build:id.expected_runtime_build,state:'succeeded',execution_stop_observed:true,
    result:{stdout:terminal.stdout,stdout_sha256:outputSHA,input_sha256:inputSHA,
      source_sha256:sourceSHA,exit_code:0,fuel_used:terminal.fuel_used}});
  pin('verify_integral.py',3416,oracleSHA);
  const reads=[];
  for(const n of [1,2]) {
    const proof=JSON.parse(run(process.execPath,[self,'--read',mode,dir]));
    assert.equal(proof.evidence_schema,'lx.archived-result/v1');
    assert.equal(proof.read_source,'retained_archive');
    assert.equal(proof.job_id,id.job_id);
    assert.equal(proof.attempt_id,id.expected_attempt_id);
    assert.equal(proof.runtime_build,id.expected_runtime_build);
    assert.equal(proof.execution_stop_observed,true);
    assert.equal(proof.result.exit_code,0);
    const bytes=Buffer.from(proof.result.stdout,'utf8');
    assert.equal(hash(bytes),outputSHA);
    assert.equal(proof.result.stdout_sha256,outputSHA);
    assert.equal(proof.result.input_sha256,inputSHA);
    assert.equal(proof.result.source_sha256,sourceSHA);
    save(path.join(dir,'read-'+n+'.json'),proof);
    reads.push({proof,bytes});
  }
  assert.deepEqual(reads[0],reads[1]);
  const certificate=JSON.parse(run('python3',['-SIB',oracle,inputPath],reads[1].bytes));
  assert.deepEqual(certificate,{result:[1,3],input_sha256:inputSHA,output_bytes:147,output_sha256:outputSHA});
  const missing=path.join(dir,'missing');
  fs.mkdirSync(missing,{mode:0o700});
  assert.deepEqual(JSON.parse(run(process.execPath,[self,'--read',mode,missing])),
    {code:'archive_result_not_found',safe_to_retry:false});
  assert.deepEqual(fs.readdirSync(missing),[]);
  const out={case:caseID,mode,archive_scope:'local-disk-support-adapter',named_fd_tested:false,
    sites_calls:0,original_case_executions:1,fresh_wasi_executions:Number(mode==='public-v59-wasi'),
    same_attempt_archive_reads:2,missing_archive_refused:true,fuel_used:terminal.fuel_used,
    source_sha256:sourceSHA,oracle:certificate};
  save(path.join(dir,'evidence.json'),out);
  console.log(JSON.stringify(out));
}
const [cmd,dir,media,extra]=process.argv.slice(2);
if(cmd==='--read') {
  assert(dir&&media&&!extra);
  console.log(JSON.stringify(await readDiskArchive(path.resolve(media),identity(dir))));
} else {
  assert(dir&&!extra&&(cmd==='public-v59-wasi'?media:!media),
    'usage: archived_sympy.mjs native|public-v59-wasi NEW_DIR [PINNED_PUBLIC_V59]');
  await smoke(cmd,path.resolve(dir),media&&path.resolve(media));
}
