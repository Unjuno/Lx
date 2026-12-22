import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {closeSync,constants,fstatSync,lstatSync,openSync,readSync,readdirSync,realpathSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import {join,resolve} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';

const SHA=x=>createHash('sha256').update(x).digest('hex');
const HEX=/^[a-f0-9]{64}$/;
const ID=/^[a-f0-9]{32}$/;
const REQUEST=/^[A-Za-z0-9_-]{1,80}$/;
const OUTPUT='legacy-178-result';
const MIME='application/octet-stream';
const OUTPUT_CAP=1024;
const ENTRY_SHA='ba43d74a9cca6bb5ad6ad3f863ee47be0e6a79ce9e4c33589da21c5ec5f87d4e';
const ENTRY_BYTES=3735;
const INPUT_SHA='c3cb58b3f8db4cdd00280a6448ed94600283f376c11e4dbccc024e7654b120ed';
const INPUT_BYTES=124;
const WASM='03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652';
const PYZIP='7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3';
const LOADER='2bf406022e920be4e1ff72c6e8ae0edfd14808e1cba5fd07499b344ff575c880';
const SHIM='699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9';
const WORKER='570943835c17cf577b6be6a818dca82b9f8255cdc027fec1128763004d96d66c';
const FUEL=650000000;
const RUNTIME_ARGS={fuel:FUEL,retain_result:true,outputs:[{name:OUTPUT,max_bytes:OUTPUT_CAP}]};
const OUTPUTS=[{name:OUTPUT,mime_type:MIME,max_bytes:OUTPUT_CAP}];
const ADAPTER='4f20d23108a794a8ac61a632b0064d0335eb6904e942aabca075397cf58d2026';
const HOT_MS=86400000;
const LIMIT=262144;
const thisFile=fileURLToPath(import.meta.url);
const adapter=fileURLToPath(new URL('../../named-poisson-readback/local_named_disk.mjs',import.meta.url));
let source, sealStage;
const expectedPandasLeaves=[{"path":"pandas/__init__.pyc","bytes":8722,"sha256":"cb64e18efd63a299fe8295236761ad35f8afe22bdfff8f7aab4aa547b7417b44","zip_crc32":"5fd38bef","format":"cpython315-pyc","magic":"520e0d0a","flags":1},{"path":"pandas/core/groupby/__init__.pyc","bytes":425,"sha256":"85efa0d0ea5d04b9d80d10fa4b99cdcfd066af7aee76ab4afbb185e1e366bd1e","zip_crc32":"101a02b9","format":"cpython315-pyc","magic":"520e0d0a","flags":1},{"path":"pandas/core/groupby/generic.pyc","bytes":148386,"sha256":"fe70cf0444f9d1eb8d3043d17b5405603bc7ad0959a9dde04de0493450c15e41","zip_crc32":"84a1a2fe","format":"cpython315-pyc","magic":"520e0d0a","flags":1},{"path":"pandas/core/groupby/groupby.pyc","bytes":194563,"sha256":"0a22282c6c96b2524d4e2736c651267662241e5433d4d70c29057ec13091f5f4","zip_crc32":"d4ec2c5d","format":"cpython315-pyc","magic":"520e0d0a","flags":1}];
const pandasStems=['pandas/__init__','pandas/core/groupby/__init__','pandas/core/groupby/generic','pandas/core/groupby/groupby'];
const buildExpected=SHA(JSON.stringify({profile:'lx.local.v71.legacy178.inline.named/v1',worker:WORKER,
 adapter:ADAPTER,wasm:WASM,zip:PYZIP,loader:LOADER,shim:SHIM,non_plot:true}));
const stateKey='research-runner/v1/state.json';
const dataset=sha=>'research-runner/v1/datasets/'+sha;
const term=(job,attempt)=>'research-runner/v1/terminal/'+job+'/'+attempt+'.json';
const archived=job=>'research-runner/v1/archived-result/'+job+'.json';
const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
const pos=(n,m)=>Number.isSafeInteger(n)&&n>0&&n<=m;
const json=new TextDecoder('utf-8',{fatal:true});
const exactKeys=(o,keys)=>assert.deepEqual(Object.keys(o).sort(),[...keys].sort());

function local(path,dir=false){
 const p=resolve(path);
 assert(path===p&&realpathSync(p)===p,'expected a canonical absolute local fixture path');
 assert(dir?lstatSync(p).isDirectory():lstatSync(p).isFile(),'wrong local object type');
 return p;
}
function bounded(path,cap,expected){
 const fd=openSync(local(path),constants.O_RDONLY|constants.O_NOFOLLOW|constants.O_NONBLOCK);
 try{
  const s=fstatSync(fd);
  assert(s.isFile()&&pos(s.size,cap)&&(expected===undefined||expected===s.size),'unexpected bounded size');
  const out=Buffer.alloc(s.size);
  let n=0;
  while(n<out.length){
   const add=readSync(fd,out,n,out.length-n,null);
   assert(add>0,'short read');n+=add;
  }
  assert.equal(readSync(fd,Buffer.alloc(1),0,1,null),0,'overlong physical object');
  return out;
 }finally{closeSync(fd);}
}
function jsonPin(path,sha){
 assert(HEX.test(sha),'exact original evidence digest required');
 const raw=bounded(path,16384);
 assert.equal(SHA(raw),sha,'original proof digest mismatch');
 return JSON.parse(json.decode(raw));
}
function footprint(bucket,records){
 const listing=readdirSync(bucket).sort();
 assert.deepEqual(listing,records.map(o=>SHA(o.key)).sort(),'sealed bucket key set');
 const peers=new Map(records.map(x=>[SHA(x.key),x]));
 return listing.map(k=>{
  const f=lstatSync(join(bucket,k),{bigint:true});
  assert(f.isFile()&&f.size===BigInt(peers.get(k).bytes),'sealed leaf size or type mismatch');
  return [k,f.dev,f.ino,f.mode,f.size,f.mtimeNs,f.ctimeNs];
 });
}
function frozen(run,expectedJob,expectedAttempt,aSha,pSha,stageSha){
 assert(ID.test(expectedJob)&&ID.test(expectedAttempt)&&HEX.test(stageSha),'exact job, attempt and signed stage required');
 const a=jsonPin(join(run,'admission.json'),aSha),p=jsonPin(join(run,'proof.json'),pSha);
 exactKeys(a,['job_id','request_id','request_fingerprint','expected_runtime_build','source_sha256','source_bytes','input_sha256','input_bytes','output_name','output_cap','stage_sha256']);
 assert(a.job_id===expectedJob&&a.request_id==='legacy-numpy-scipy-pandas-local'&&REQUEST.test(a.request_id)&&HEX.test(a.request_fingerprint)&&
   a.expected_runtime_build===buildExpected&&a.source_sha256===ENTRY_SHA&&a.source_bytes===ENTRY_BYTES&&
   a.input_sha256===INPUT_SHA&&a.input_bytes===INPUT_BYTES&&a.output_name===OUTPUT&&a.output_cap===OUTPUT_CAP&&a.stage_sha256===stageSha,'wrong inline intake');
 assert(p.schema==='lx.local.legacy178_physical_seal/v1'&&p.production===false&&p.actual_wasi_runs===1&&p.normal_stop===true&&
   p.job_id===a.job_id&&p.attempt_id===expectedAttempt&&p.request_id===a.request_id&&p.request_fingerprint===a.request_fingerprint&&
   p.admission_sha256===aSha&&p.runtime_build===a.expected_runtime_build&&p.stage_sha256===stageSha&&
   p.source_sha256===ENTRY_SHA&&p.source_bytes===ENTRY_BYTES&&p.input_sha256===INPUT_SHA&&p.input_bytes===INPUT_BYTES&&
   p.wasm_sha256===WASM&&p.python_zip_sha256===PYZIP&&p.object_count===4&&HEX.test(p.snapshot_sha256)&&
   p.named_output_reads_by_writer===0&&p.writer_direct_integrity_check_only===true&&p.input_registrations===0&&
   p.local_empty_ledger_bootstrap===true&&p.external_calls===0&&pos(p.fuel_used,FUEL),'wrong or incomplete new local writer seal');
 exactKeys(p.output,['name','bytes','sha256']);
 assert(p.output.name===OUTPUT&&pos(p.output.bytes,OUTPUT_CAP)&&HEX.test(p.output.sha256),'unknown measured named output');
 assert(Array.isArray(p.objects)&&p.objects.length===4,'extra or missing objects');
 const keys=[stateKey,term(a.job_id,p.attempt_id),archived(a.job_id),dataset(p.output.sha256)].sort();
 assert.equal(new Set(keys).size,4);
 p.objects.forEach((o,i)=>{
  assert.deepEqual(Object.keys(o),['key','bytes','sha256']);
  assert(o.key===keys[i]&&pos(o.bytes,LIMIT)&&HEX.test(o.sha256),'invalid sealed record');
  if(o.key===dataset(p.output.sha256))assert(o.bytes===p.output.bytes&&o.sha256===p.output.sha256,'wrong stored output descriptor');
 });
 assert.equal(SHA(JSON.stringify(p.objects)),p.snapshot_sha256,'physical key/hash snapshot differs');
 return {a,p};
}
function stageCheck(stageSha,a){
 const s=jsonPin(join(sealStage,'stage.json'),stageSha);
 assert(s.schema==='lx.local.legacy178.inline_preflight/v1'&&s.production===false&&s.guests_started===0&&
   s.named_observed===null&&s.input_provenance==='verified pinned local ZIP','wrong preflight identity');
 assert.deepEqual(s.named,{name:OUTPUT,max_bytes:OUTPUT_CAP});
 assert(Number.isSafeInteger(s.pandas_source_leaves)&&s.pandas_source_leaves===0&&
   Number.isSafeInteger(s.pandas_bytecode_leaves)&&s.pandas_bytecode_leaves===297,'not the observed exact restored archive layout');
 assert(s.pandas_inventory&&pos(s.pandas_inventory.root_prefix_entries,1000000)&&
   pos(s.pandas_inventory.groupby_prefix_entries,s.pandas_inventory.root_prefix_entries),'invalid measured pandas inventory');
 assert(Array.isArray(s.pandas_zipimport_leaves)&&s.pandas_zipimport_leaves.length===pandasStems.length);
 assert.deepEqual(s.pandas_zipimport_leaves,expectedPandasLeaves,'restore-receiver physical module records changed');
 for(const [i,leaf] of s.pandas_zipimport_leaves.entries()){
  assert(leaf.path===pandasStems[i]+'.pyc'&&leaf.format==='cpython315-pyc'&&
   leaf.magic==='520e0d0a'&&[0,1,3].includes(leaf.flags)&&pos(leaf.bytes,2097152)&&leaf.bytes>16&&
   HEX.test(leaf.sha256)&&/^[a-f0-9]{8}$/.test(leaf.zip_crc32),'invalid actual restored CPython leaf receipt');
 }
 assert.deepEqual(s.source,{bytes:ENTRY_BYTES,sha256:ENTRY_SHA});
 assert.deepEqual(s.original_input,{bytes:INPUT_BYTES,sha256:INPUT_SHA});
 assert.deepEqual(s.wasm,[44926129,WASM]);
 assert.deepEqual(s.python_zip,[33388683,PYZIP]);
 const bytes=bounded(join(sealStage,'fixed_legacy_178.py'),16384,ENTRY_BYTES);
 assert.equal(SHA(bytes),ENTRY_SHA,'wrong physical fixed inline source');
 const code=json.decode(bytes);
 assert.equal(SHA(JSON.stringify({code,inputs:RUNTIME_ARGS,language:'site-wasi-python'})),a.request_fingerprint,
   'the original admission does not identify the verified inline source');
}

let phase='preflight';
let namedAttempts=0;
async function one(run,bucket,f){
 const {a,p}=f;
 const before=footprint(bucket,p.objects);
 assert.equal(SHA(bounded(adapter,65536)),ADAPTER,'existing read-only adapter changed');
 const {openDiskProbeLog,loadPinnedWorker,callLocalMcp,digest}=await import(pathToFileURL(adapter).href);
 const worker=await loadPinnedWorker(local(source,true));
 const disk=openDiskProbeLog(bucket,{readOnly:true});
 const record=new Map(p.objects.map(o=>[o.key,o]));
 let prohibited=0;
 const reject=()=>{prohibited++;throw Error('independent reader can never launch, dispatch or fetch');};
 const tap=Object.freeze({...disk.bucket,
   head:reject,
   async get(key,options){
    const expect=record.get(key);
    assert(expect&&!options,'unadmitted physical read');
    const obj=await disk.bucket.get(key);
    assert(obj&&obj.size===expect.bytes,'sealed object absent or wrong length');
    // arrayBuffer copies the get's already loaded bytes, not a second file or MCP read.
    if(key!==dataset(p.output.sha256)) assert.equal(digest(new Uint8Array(await obj.arrayBuffer())),expect.sha256,'sealed non-output object mismatch');
    return obj;
   }
 });
 const ledger=await (await tap.get(stateKey)).json();
 assert(ledger.active===null&&ledger.past.length===1&&ledger.requests.length===1,'not the isolated writer ledger');
 const row=ledger.past[0];
 assert(row.id===a.job_id&&row.attempt_id===p.attempt_id&&pos(row.finished_at,Number.MAX_SAFE_INTEGER-HOT_MS-1),'normal terminal not found');
 Date.now=()=>row.finished_at+HOT_MS+1;
 globalThis.l1BuildRuntimeDigest=a.expected_runtime_build;
 globalThis.l1LoadWasi=reject;globalThis.fetch=reject;
 const rpc=(name,args)=>callLocalMcp(worker,tap,name,args,reject);
 phase='receipt';
 const original=await rpc('runner_request_receipt',{request_id:a.request_id,expected_fingerprint:a.request_fingerprint});
 assert(original.request_id===a.request_id&&original.request_fingerprint===a.request_fingerprint&&
   original.job_id===a.job_id&&original.attempt_id===p.attempt_id&&original.state==='succeeded'&&
   original.stop_observed===true&&original.dispatch==='not_requested','original receipt mismatch');
 phase='terminal';
 const t=await rpc('runner_result',{job_id:a.job_id});
 const m=t.execution_manifest,r=t.result;
 assert(t.job_id===a.job_id&&t.attempt_id===p.attempt_id&&t.finished_at===row.finished_at&&t.state==='succeeded'&&t.stop_observed===true,'wrong terminal identity');
 assert(m?.schema==='l1.execution/v1'&&m.runtime==='site-wasi-python'&&m.runtime_build===a.expected_runtime_build&&
   m.request_fingerprint===a.request_fingerprint&&m.result_retention==='archived'&&m.abi==='wasi_snapshot_preview1'&&
   m.python_version==='3.15.2'&&m.source_sha256===ENTRY_SHA&&m.source_bytes===ENTRY_BYTES&&
   !['project','datasets','dataset','dependency_ids','directory_dependency_id','artifact'].some(k=>own(m,k)),
   'wrong fixed runtime or original inline source/shape');
 assert.deepEqual(m.file_versions,[]);
 assert.deepEqual(m.outputs,OUTPUTS);
 assert.deepEqual(m.limits,{fuel:FUEL,guest_linear_memory_bytes:100663296,stdout_bytes:4000,stderr_bytes:2000});
 assert(r?.exit_code===0&&r.termination===null&&r.stdout===''&&r.stderr===''&&r.stdout_truncated===false&&r.stderr_truncated===false&&
  r.fuel_used===p.fuel_used&&pos(r.fuel_used,FUEL),'normal untruncated guest not shown by terminal');
 const descriptor={name:OUTPUT,dataset_id:p.output.sha256,sha256:p.output.sha256,bytes:p.output.bytes,mime_type:MIME};
 assert.deepEqual(r.binary_outputs,[descriptor]);
 phase='physical-named-output';namedAttempts++;
 const read=await rpc('runner_output_read',{job_id:a.job_id,name:OUTPUT,offset:0,length:p.output.bytes});
 assert(read.job_id===a.job_id&&read.attempt_id===p.attempt_id&&read.name===OUTPUT&&read.offset===0&&read.length===descriptor.bytes&&
   read.bytes===descriptor.bytes&&read.mime_type===MIME&&read.dataset_id===descriptor.sha256&&read.sha256===descriptor.sha256&&
   read.chunk_sha256===descriptor.sha256&&typeof read.base64==='string','named output read identity mismatch');
 const raw=Buffer.from(read.base64,'base64');
 assert(raw.length===descriptor.bytes&&raw.toString('base64')===read.base64&&SHA(raw)===descriptor.sha256,'wrong full named bytes');
 assert.equal(JSON.parse(json.decode(raw)).input_sha256,INPUT_SHA,'result lacks fixed original input identity');
 const lineage=[stateKey,archived(a.job_id),term(a.job_id,p.attempt_id)];
 assert.deepEqual(disk.events,[stateKey,...lineage,...lineage,...lineage,term(a.job_id,p.attempt_id),dataset(p.output.sha256)]
  .map(key=>({op:'get',key,present:true})),'did not use the physical cold archive and named blob');
 assert.equal(prohibited,0);
 assert.deepEqual(footprint(bucket,p.objects),before);
 return {reader_pid:process.pid,job_id:a.job_id,attempt_id:p.attempt_id,request_id:a.request_id,
  request_fingerprint:a.request_fingerprint,runtime_build:a.expected_runtime_build,source_sha256:ENTRY_SHA,
  original_input_sha256:INPUT_SHA,output_name:OUTPUT,output_bytes:raw.length,output_sha256:SHA(raw),raw_base64:read.base64,
  normal_stop:true,fuel_used:r.fuel_used,named_requests:1,local_storage_mutations:0,guest_starts:0,external_calls:0};
}

try{
 const [mode,sourceDir,runDir,stageDir,job,attempt,aSha,pSha,stageSha]=process.argv.slice(2);
 assert(process.argv.length===11&&['--parent','--child'].includes(mode),'expected mode SOURCE RUN_DIR STAGE_DIR JOB ATTEMPT ADMISSION_SHA PROOF_SHA STAGE_SHA');
 source=local(sourceDir,true);
 sealStage=local(stageDir,true);
 const run=local(runDir,true);
 const bucket=local(join(run,'objects'),true);
 assert((lstatSync(bucket).mode&0o077)===0,'bucket must remain private');
 const f=frozen(run,job,attempt,aSha,pSha,stageSha);
 if(mode==='--child'){
  const result=await one(run,bucket,f);
  console.log(JSON.stringify(result));
 }else{
  const before=footprint(bucket,f.p.objects);
  stageCheck(stageSha,f.a);
  const reads=[];
  for(let i=0;i<2;i++){
   phase='reader-'+(i+1);
   const q=spawnSync(process.execPath,[thisFile,'--child',source,run,sealStage,job,attempt,aSha,pSha,stageSha],
    {encoding:'utf8',timeout:15000,maxBuffer:16384,env:{}});
   assert.ifError(q.error);
   assert.equal(q.status,0,'child stopped: '+q.stderr.slice(0,440));
   const result=JSON.parse(q.stdout);
   reads.push(result);
  }
  const {reader_pid:pid1,...a}=reads[0],{reader_pid:pid2,...b}=reads[1];
  assert(Number.isSafeInteger(pid1)&&Number.isSafeInteger(pid2)&&pid1!==pid2);
  assert.deepEqual(a,b,'independent readback proofs differ');
  assert.deepEqual(footprint(bucket,f.p.objects),before);
  const {named_requests:_count,...out}=a;
  console.log(JSON.stringify({schema:'lx.local.legacy178.named_readback/v1',scope:'local_physical_named_archive',...out,
   reader_pids:[pid1,pid2],named_requests:2,admission_sha256:aSha,writer_proof_sha256:pSha,writer_snapshot_sha256:f.p.snapshot_sha256,
   writer_reported_wasi_runs:1,guest_start_proven_by_reader:false,synthetic_age:true,official_sites_observed:false,physical_r2_observed:false}));
 }
}catch(e){
 console.error(JSON.stringify({scope:'local-only',phase,named_attempts_in_this_process:namedAttempts,reason:String(e?.message??e).slice(0,600)}));
 process.exitCode=1;
}
