import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {closeSync,constants,fstatSync,lstatSync,openSync,readSync,readdirSync,realpathSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import {dirname,join,resolve} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';

const SHA=x=>createHash('sha256').update(x).digest('hex');
const HEX=/^[a-f0-9]{64}$/;
const ID=/^[a-f0-9]{32}$/;
const REQUEST=/^[A-Za-z0-9_-]{1,80}$/;
const ENTRY='lx_portable_fem_vtu';
const MIME='application/octet-stream';
const PROJECT='2175d81c09b1e9601d96f9be3b2cfcbd95f8fb7e1cd4e03b9f38342b1721e9be';
const PROJECT_BYTES=2159;
const VTU_DEP='642ef78794107a42eaf94ea9f44ebd1000ac608c19988feedd35d695e6a6dcb7';
const VTU_DEP_BYTES=71156;
const CONFIG='1f5ed032257be4740c5956d74e6593407db676f132b167079607ce0a4df85cfe';
const CONFIG_BYTES=32;
const SPECS=Object.freeze([{name:'metrics',mime_type:MIME,max_bytes:4096},{name:'mesh',mime_type:MIME,max_bytes:262144}]);
const RPC_RANGE_CAP=8192; // Stock runner_output_read; whole-object size is separately bounded by SPECS.
const DIR='32f2cb282e8bee724e52d3bb3eac206c9115cb4c4b2e14dbf89ec8febc7ad3a5';
const DIR_BYTES=622740;
const ADAPTER='4f20d23108a794a8ac61a632b0064d0335eb6904e942aabca075397cf58d2026';
const HOT_MS=86400000;
const LIMIT=262144;
const thisFile=fileURLToPath(import.meta.url);
const adapter=fileURLToPath(new URL('../../named-poisson-readback/local_named_disk.mjs',import.meta.url));
let source, sealStage;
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
function frozen(run,expectedJob,expectedAttempt,aSha,pSha){
 assert(ID.test(expectedJob)&&ID.test(expectedAttempt),'exact new job and attempt required');
 const a=jsonPin(join(run,'admission.json'),aSha),p=jsonPin(join(run,'proof.json'),pSha);
 exactKeys(a,['job_id','request_id','request_fingerprint','expected_runtime_build','project_id']);
 assert(a.job_id===expectedJob&&REQUEST.test(a.request_id)&&HEX.test(a.request_fingerprint)&&HEX.test(a.expected_runtime_build)&&a.project_id===PROJECT,'wrong intake');
 assert(p.schema==='lx.local.portable_fem_physical_seal/v1'&&p.production===false&&p.actual_wasi_runs===1&&
 p.job_id===a.job_id&&p.attempt_id===expectedAttempt&&p.admission_sha256===aSha&&p.runtime_build===a.expected_runtime_build&&
 p.object_count===8&&HEX.test(p.snapshot_sha256)&&p.normal_stop===true&&pos(p.fuel_used,650000000),'wrong writer seal');
 assert.deepEqual(p.directory,{bytes:DIR_BYTES,sha256:DIR,leaves:140});
 assert.deepEqual(p.input,{name:'config',bytes:CONFIG_BYTES,sha256:CONFIG});
 assert.deepEqual(p.meshio_dependency,{bytes:VTU_DEP_BYTES,sha256:VTU_DEP});
 assert(Array.isArray(p.outputs)&&p.outputs.length===SPECS.length,'wrong number of observed named outputs');
 p.outputs.forEach((o,i)=>{
  exactKeys(o,['name','bytes','sha256']);
  const spec=SPECS[i];
  assert(o.name===spec.name&&pos(o.bytes,spec.max_bytes)&&HEX.test(o.sha256),'unknown measured named output '+spec.name);
 });
 assert(Array.isArray(p.objects)&&p.objects.length===8,'extra or missing objects');
 const inputObjects=[
  {sha256:PROJECT,bytes:PROJECT_BYTES},{sha256:VTU_DEP,bytes:VTU_DEP_BYTES},{sha256:CONFIG,bytes:CONFIG_BYTES}
 ];
 const typed=new Map([...inputObjects,...p.outputs].map(x=>[dataset(x.sha256),x]));
 const keys=[stateKey,term(a.job_id,p.attempt_id),archived(a.job_id),...typed.keys()].sort();
 assert.equal(keys.length,8,'ambiguous artifact identity');
 p.objects.forEach((o,i)=>{
  assert.deepEqual(Object.keys(o),['key','bytes','sha256']);
  assert(o.key===keys[i]&&pos(o.bytes,LIMIT)&&HEX.test(o.sha256),'invalid sealed record');
  const typedObject=typed.get(o.key);
  if(typedObject)assert(o.bytes===typedObject.bytes&&o.sha256===typedObject.sha256,'wrong immutable object pin');
 });
 assert.equal(SHA(JSON.stringify(p.objects)),p.snapshot_sha256,'physical key/hash snapshot differs');
 return {a,p};
}

let phase='preflight';
let namedAttempts=0;
async function one(bucket,f){
 const {a,p}=f;
 const before=footprint(bucket,p.objects);
 assert.equal(SHA(bounded(adapter,65536)),ADAPTER,'existing read-only adapter changed');
 const {openDiskProbeLog,loadPinnedWorker,callLocalMcp,digest}=await import(pathToFileURL(adapter).href);
 const worker=await loadPinnedWorker(local(source,true));
 const bundle=await import(pathToFileURL(join(source,'project-bundle.mjs')).href);
 const stock={project_id:PROJECT,entry_module:ENTRY,argv:[]};
 const stockCode=bundle.l1ProjectProgram(stock);
 const disk=openDiskProbeLog(bucket,{readOnly:true});
 const record=new Map(p.objects.map(o=>[o.key,o]));
 const outputKeys=new Set(p.outputs.map(o=>dataset(o.sha256)));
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
    if(!outputKeys.has(key))assert.equal(digest(new Uint8Array(await obj.arrayBuffer())),expect.sha256,'sealed non-output object mismatch');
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
   m.directory_dependency_id===DIR&&m.source_sha256===SHA(stockCode)&&m.source_bytes===Buffer.byteLength(stockCode)&&
   !['dataset','artifact'].some(k=>own(m,k)),'wrong fixed runtime, project entry, or dependency shape');
 assert.deepEqual(m.file_versions,[]);
 assert.deepEqual(m.project,stock);
 assert.deepEqual(m.directory_dependency_id,DIR);
 assert.deepEqual(m.dependency_ids,[VTU_DEP]);
 assert.deepEqual(m.datasets,[{name:'config',dataset_id:CONFIG,offset_bytes:0,length_bytes:CONFIG_BYTES,sha256:CONFIG}]);
 assert.deepEqual(m.outputs,SPECS);
 assert(r?.exit_code===0&&r.termination===null&&r.stdout===''&&r.stderr===''&&r.stdout_truncated===false&&r.stderr_truncated===false&&
   r.fuel_used===p.fuel_used&&pos(r.fuel_used,650000000),'normal one guest and terminal evidence do not match');
 const descriptors=p.outputs.map(x=>({name:x.name,dataset_id:x.sha256,sha256:x.sha256,bytes:x.bytes,mime_type:MIME}));
 assert.deepEqual(r.binary_outputs,descriptors);
 const lineage=[stateKey,archived(a.job_id),term(a.job_id,p.attempt_id)];
 const expectedGets=[stateKey,...lineage,...lineage];
 const outputs=[];
 for(const spec of descriptors){
  phase='physical-name-'+spec.name;
  const parts=[], ranges=[];
  let cursor=0;
  while(cursor<spec.bytes){
   const length=Math.min(RPC_RANGE_CAP,spec.bytes-cursor);
   namedAttempts++;
   const read=await rpc('runner_output_read',{job_id:a.job_id,name:spec.name,offset:cursor,length});
   assert(read.job_id===a.job_id&&read.attempt_id===p.attempt_id&&read.name===spec.name&&read.offset===cursor&&read.length===length&&
    read.bytes===spec.bytes&&read.mime_type===MIME&&read.dataset_id===spec.sha256&&read.sha256===spec.sha256&&
    HEX.test(read.chunk_sha256)&&typeof read.base64==='string','named range or full descriptor mismatch');
   const raw=Buffer.from(read.base64,'base64');
   assert(raw.length===length&&raw.toString('base64')===read.base64&&SHA(raw)===read.chunk_sha256,'wrong physical chunk bytes');
   ranges.push({offset:cursor,bytes:length,sha256:read.chunk_sha256});parts.push(raw);cursor+=raw.length;
   expectedGets.push(...lineage,term(a.job_id,p.attempt_id),dataset(spec.sha256));
  }
  const raw=Buffer.concat(parts);
  assert(raw.length===spec.bytes&&SHA(raw)===spec.sha256,'full named result checksum mismatch');
  outputs.push({name:spec.name,output_bytes:raw.length,output_sha256:spec.sha256,raw_base64:raw.toString('base64'),ranges});
 }
 assert.deepEqual(disk.events,expectedGets.map(key=>({op:'get',key,present:true})),'expected exact cold archive and named-range reads');
 assert.equal(prohibited,0);
 assert.deepEqual(footprint(bucket,p.objects),before);
 return {reader_pid:process.pid,job_id:a.job_id,attempt_id:p.attempt_id,request_id:a.request_id,
  request_fingerprint:a.request_fingerprint,runtime_build:a.expected_runtime_build,project_id:PROJECT,
  directory_sha256:DIR,meshio_dependency_sha256:VTU_DEP,input_name:'config',input_sha256:CONFIG,
  outputs,normal_stop:true,fuel_used:r.fuel_used,named_requests:namedAttempts,local_storage_mutations:0,guest_starts:0,external_calls:0};
}

try{
 const [mode,sourceDir,runDir,directoryPath,job,attempt,aSha,pSha]=process.argv.slice(2);
 assert(process.argv.length===10&&['--parent','--child'].includes(mode),'expected mode SOURCE RUN_DIR DIRECTORY JOB ATTEMPT ADMISSION_SHA PROOF_SHA');
 source=local(sourceDir,true);
 sealStage=dirname(local(directoryPath));
 const run=local(runDir,true);
 const bucket=local(join(run,'objects'),true);
 assert((lstatSync(bucket).mode&0o077)===0,'bucket must remain private');
 const f=frozen(run,job,attempt,aSha,pSha);
 if(mode==='--child'){
  const result=await one(bucket,f);
  console.log(JSON.stringify(result));
 }else{
  const before=footprint(bucket,f.p.objects);
  for(const [sha,bytes,label] of [[PROJECT,PROJECT_BYTES,'Project'],[VTU_DEP,VTU_DEP_BYTES,'meshio ZIP'],[CONFIG,CONFIG_BYTES,'config']])
   assert.equal(SHA(bounded(join(bucket,SHA(dataset(sha))),LIMIT,bytes)),sha,'physical '+label+' SHA');
  const rawDir=bounded(directoryPath,2097152,DIR_BYTES);
  assert(rawDir.subarray(0,8).toString('ascii')==='LXDIR001'&&SHA(rawDir)===DIR,'physical old directory dependency SHA');
  const reads=[];
  for(let i=0;i<2;i++){
   phase='reader-'+(i+1);
   const q=spawnSync(process.execPath,[thisFile,'--child',source,run,directoryPath,job,attempt,aSha,pSha],
    {encoding:'utf8',timeout:30000,maxBuffer:786432,env:{}});
   assert.ifError(q.error);
   assert.equal(q.status,0,'child stopped: '+q.stderr.slice(0,440));
   const result=JSON.parse(q.stdout);
   reads.push(result);
  }
  const {reader_pid:pid1,...a}=reads[0],{reader_pid:pid2,...b}=reads[1];
  assert(Number.isSafeInteger(pid1)&&Number.isSafeInteger(pid2)&&pid1!==pid2);
  assert.deepEqual(a,b,'independent readback proofs differ');
  assert.deepEqual(footprint(bucket,f.p.objects),before);
  const {named_requests:perReader,...out}=a;
  assert(perReader===a.outputs.reduce((n,o)=>n+o.ranges.length,0),'miscounted range observations');
  console.log(JSON.stringify({schema:'lx.local.portable_fem.named_readback/v1',scope:'local_physical_named_archive',...out,
   reader_pids:[pid1,pid2],full_reads_per_named_output:2,named_rpc_range_requests:2*perReader,range_rpc_cap:RPC_RANGE_CAP,
   admission_sha256:aSha,writer_proof_sha256:pSha,writer_snapshot_sha256:f.p.snapshot_sha256,
   writer_reported_wasi_runs:1,guest_start_proven_by_reader:false,synthetic_age:true,official_sites_observed:false,physical_r2_observed:false}));
 }
}catch(e){
 console.error(JSON.stringify({scope:'local-only',phase,named_attempts_in_this_process:namedAttempts,reason:String(e?.message??e).slice(0,600)}));
 process.exitCode=1;
}
