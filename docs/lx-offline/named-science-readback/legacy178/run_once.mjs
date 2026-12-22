/* One held v71 command-WASI #178 with a new local physical named seal. */
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {constants, closeSync, fstatSync, fsyncSync, lstatSync, mkdirSync, openSync, readSync, readdirSync, realpathSync, writeFileSync} from "node:fs";
import {dirname, join, resolve} from "node:path";
import {fileURLToPath,pathToFileURL} from "node:url";
import {gunzipSync} from "node:zlib";

const [mode, source, stage, fullZip, run, stagePin]=process.argv.slice(2);
assert.equal(process.argv.length,8,"--run-local-178-once source stage full-zip fresh-run stage-sha");
const adapter=fileURLToPath(new URL('../../named-poisson-readback/local_named_disk.mjs',import.meta.url));
assert.equal(mode,"--run-local-178-once");
const pin={
  worker:"570943835c17cf577b6be6a818dca82b9f8255cdc027fec1128763004d96d66c",
  adapter:"4f20d23108a794a8ac61a632b0064d0335eb6904e942aabca075397cf58d2026",
  source:"ba43d74a9cca6bb5ad6ad3f863ee47be0e6a79ce9e4c33589da21c5ec5f87d4e",
  original:"c3cb58b3f8db4cdd00280a6448ed94600283f376c11e4dbccc024e7654b120ed",
  wasm:"03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652",
  wasmGzip:"e8e3fab422755004d4a48581a0098e03686de5aeeb2a697d40f04ce53c9d9770",
  zip:"7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3",
  loader:"2bf406022e920be4e1ff72c6e8ae0edfd14808e1cba5fd07499b344ff575c880",
  shim:"699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9",
  spec:"305219367d0571dc66db6aa4c43e0c00d386f051813807bf8275d63701482a9b",
};
const name="legacy-178-result", cap=1024, rid="legacy-numpy-scipy-pandas-local", fuel=650000000;
const BLOB="research-runner/v1/datasets/", ARCHIVE="research-runner/v1/archived-result/", TERMINAL="research-runner/v1/terminal/";
const sha=b=>createHash("sha256").update(b).digest("hex");
const id=x=>/^[0-9a-f]{32}$/.test(x??"");
const hash=x=>/^[0-9a-f]{64}$/.test(x??"");
const same=(a,b)=>a.dev===b.dev&&a.ino===b.ino&&a.size===b.size&&a.mtimeNs===b.mtimeNs&&a.ctimeNs===b.ctimeNs;
const text=b=>new TextDecoder("utf-8",{fatal:true}).decode(b);
const json=b=>JSON.parse(text(b));
const content=x=>Buffer.from(JSON.stringify(x)+"\n");

function canonicalPath(p) {assert(p===resolve(p)&&p===realpathSync(p),"canonical path required");}
function privateDir(p) {
  canonicalPath(p);
  const s=lstatSync(p);
  assert(s.isDirectory()&&s.uid===process.getuid()&&(s.mode&0o077)===0,"private owner directory required");
}
function bytes(file,max,size,digest){
  canonicalPath(file);
  const fd=openSync(file,constants.O_RDONLY|constants.O_NOFOLLOW|constants.O_NONBLOCK);
  try{
    const s=fstatSync(fd,{bigint:true});
    assert(s.isFile()&&s.size>0n&&s.size<=BigInt(max),"bounded regular file");
    if(size!==undefined)assert.equal(s.size,BigInt(size),"unexpected size");
    const data=Buffer.alloc(Number(s.size)+1);
    let n=0;
    // Bound the read to the original regular file length plus one.
    while(n<data.length){
      const k=readSync(fd,data,n,data.length-n,null);
      if(k===0)break;
      n+=k;
    }
    const raw=data.subarray(0,n);
    assert.equal(BigInt(raw.length),s.size,"unstable read size");
    assert(same(s,fstatSync(fd,{bigint:true}))&&same(s,lstatSync(file,{bigint:true})),"file changed");
    if(digest!==undefined)assert.equal(sha(raw),digest,"digest mismatch");
    return raw;
  }finally{closeSync(fd);}
}
function syncDir(p){
  const fd=openSync(p,constants.O_RDONLY|constants.O_DIRECTORY|constants.O_NOFOLLOW);
  try{fsyncSync(fd);}finally{closeSync(fd);}
}
function save(path,obj){
  const data=content(obj);
  const fd=openSync(path,"wx",0o600);
  try{writeFileSync(fd,data);fsyncSync(fd);}finally{closeSync(fd);}
  syncDir(dirname(path));
  return data;
}
function scientific(data){
  const out=json(data);
  assert.deepEqual(Object.keys(out).sort(),["cases","input_sha256","kernels","numpy","outcome","pandas","schema","scipy"]);
  assert.equal(out.schema,1);
  assert.equal(out.outcome,"passed");
  assert.equal(out.input_sha256,pin.original);
  assert.deepEqual([out.numpy,out.scipy,out.pandas],["2.5.4","1.18.1","3.1.0"]);
  assert.deepEqual(out.kernels,{solve:"scipy.linalg.solve",groupby:"pandas.DataFrame.groupby.sum"});
  assert(out.cases.length===1&&out.cases[0].id==="numpy-scipy-pandas","wrong fixed case");
  const v=out.cases[0];
  assert.deepEqual(Object.keys(v).sort(),["groups","id","solution"]);
  assert.deepEqual(v.groups,{a:3,b:4});
  assert(v.solution.length===2&&v.solution.every(Number.isFinite),"finite dense solution");
  const [x,y]=v.solution;
  assert(Math.max(Math.abs(x-2),Math.abs(y-3))<=1e-12&&
         Math.max(Math.abs(3*x+y-9),Math.abs(x+2*y-8))<=1e-12,"original solution/residual tolerance");
}
canonicalPath(source);
privateDir(stage);
canonicalPath(adapter);
privateDir(dirname(fullZip));
assert(hash(stagePin)&&run===resolve(run),"fixed stage SHA and absolute new run root");
privateDir(dirname(run));
const receipt=json(bytes(join(stage,"stage.json"),16384,undefined,stagePin));
assert.equal(receipt.schema,"lx.local.legacy178.inline_preflight/v1");
assert.equal(receipt.production,false);
assert.equal(receipt.guests_started,0);
assert.equal(receipt.named_observed,null);
assert.deepEqual(receipt.source,{bytes:3735,sha256:pin.source});
assert.deepEqual(receipt.original_input,{bytes:124,sha256:pin.original});
assert.deepEqual(receipt.wasm,[44926129,pin.wasm]);
assert.deepEqual(receipt.python_zip,[33388683,pin.zip]);
assert.equal(receipt.input_provenance,"verified pinned local ZIP");
assert.deepEqual(receipt.named,{name,max_bytes:cap});
assert([receipt.pandas_source_leaves,receipt.pandas_bytecode_leaves].every(v=>Number.isSafeInteger(v)&&v>=0));
assert(receipt.pandas_source_leaves+receipt.pandas_bytecode_leaves>0);
const pandasStems=["pandas/__init__","pandas/core/groupby/__init__","pandas/core/groupby/generic","pandas/core/groupby/groupby"];
assert(Array.isArray(receipt.pandas_zipimport_leaves)&&receipt.pandas_zipimport_leaves.length===pandasStems.length);
for(const [i,leaf] of receipt.pandas_zipimport_leaves.entries()){
  const bytecode=leaf.format==="cpython315-pyc";
  assert(bytecode||leaf.format==="python-source","unknown pandas module format");
  assert.equal(leaf.path,pandasStems[i]+(bytecode?".pyc":".py"));
  assert(Number.isSafeInteger(leaf.bytes)&&leaf.bytes>0&&leaf.bytes<=2*1024*1024&&hash(leaf.sha256)&&/^[0-9a-f]{8}$/.test(leaf.zip_crc32));
  if(bytecode)assert(leaf.magic==="520e0d0a"&&[0,1,3].includes(leaf.flags));
}
const code=text(bytes(join(stage,"fixed_legacy_178.py"),16384,3735,pin.source));
assert.equal(Buffer.byteLength(code,"utf8"),3735);
const zip=bytes(fullZip,33388683,33388683,pin.zip);
const wasm=gunzipSync(bytes(join(source,"fixtures/site-wasi/python315-metered.wasm.gz"),12120017,12120017,pin.wasmGzip),{maxOutputLength:44926129});
assert.equal(wasm.length,44926129);
assert.equal(sha(wasm),pin.wasm);
const loader=join(stage,"site-wasi-runtime.mjs");
bytes(loader,256*1024,undefined,pin.loader);
assert.deepEqual(bytes(join(stage,"shim/package.json"),64),Buffer.from('{"type":"module"}\n'));
const shimFiles=["debug.js","fd.js","fs_mem.js","fs_opfs.js","index.js","strace.js","tsconfig.tsbuildinfo","wasi.js","wasi_defs.js"];
assert.equal(sha(JSON.stringify(shimFiles.map(n=>[n,sha(bytes(join(stage,"shim/dist",n),70086))]))),pin.shim);
assert.deepEqual(readdirSync(join(stage,"shim/dist")).sort(),[...shimFiles].sort());
const spec=json(bytes(join(stage,"runtime-archive.json"),170520,170520,pin.spec));
assert.deepEqual([spec.python.zip_bytes,spec.python.zip_sha256],[33388683,pin.zip]);
const plotPaths=Object.keys(spec.paths);
assert(plotPaths.length===204&&plotPaths.includes("matplotlibrc"));
const nonPlot=Object.fromEntries(plotPaths.map(n=>[n,[0,0]]));
bytes(join(source,"research-runner.mjs"),256*1024,undefined,pin.worker);
bytes(adapter,256*1024,7289,pin.adapter);
const {callLocalMcp,loadPinnedWorker,openDiskProbeLog,stateKey}=await import(pathToFileURL(adapter).href);
const {createWasiRunner}=await import(pathToFileURL(loader).href);
const worker=await loadPinnedWorker(source);
const module=new WebAssembly.Module(wasm);
assert(WebAssembly.Module.imports(module).every(m=>m.module==="wasi_snapshot_preview1"&&m.kind==="function"));
const perGuest=createWasiRunner(module,zip,new Uint8Array(),nonPlot);
const localBuild=sha(JSON.stringify({profile:"lx.local.v71.legacy178.inline.named/v1",worker:pin.worker,
  adapter:pin.adapter,wasm:pin.wasm,zip:pin.zip,loader:pin.loader,shim:pin.shim,non_plot:true}));
const options={fuel,retain_result:true,outputs:[{name,max_bytes:cap}]};
const fp=sha(JSON.stringify({code,inputs:options,language:"site-wasi-python"}));
const outputSpec=[{name,mime_type:"application/octet-stream",max_bytes:cap}];
const expectedManifest={
  schema:"l1.execution/v1",runtime:"site-wasi-python",runtime_build:localBuild,request_fingerprint:fp,
  source_sha256:pin.source,source_bytes:3735,file_versions:[],outputs:outputSpec,result_retention:"archived",
  python_version:"3.15.2",abi:"wasi_snapshot_preview1",
  limits:{fuel,guest_linear_memory_bytes:100663296,stdout_bytes:4000,stderr_bytes:2000},
};
const forbid=()=>{throw Error("unreserved operation");};
globalThis.fetch=forbid;
globalThis.l1BuildRuntimeDigest=localBuild;

mkdirSync(run,{mode:0o700}); // Atomic reservation. Never reuse or replay this root.
syncDir(dirname(run));
save(join(run,"started.json"),{schema:"lx.local.legacy178_inline_start/v1",production:false,
  request_id:rid,request_fingerprint:fp,stage_sha256:stagePin,source_sha256:pin.source,input_sha256:pin.original,
  runtime_build:localBuild,wasm_sha256:pin.wasm,python_zip_sha256:pin.zip,actual_wasi_runs_at_reservation:0,no_replay:true});
const objectsDir=join(run,"objects");
mkdirSync(objectsDir,{mode:0o700});
const {bucket:disk,events}=openDiskProbeLog(objectsDir);
const empty=JSON.stringify({active:null,past:[],requests:[]});
assert(await disk.put(stateKey,empty,{onlyIf:new Headers({"If-None-Match":"*"})}),"failed to seed the new private ledger");
let job=null,attempt=null,observed=null,invocations=0;
const tasks=[];
const archiveKey=()=>ARCHIVE+job+".json", terminalKey=()=>TERMINAL+job+"/"+attempt+".json";
const namedKey=()=>BLOB+observed.sha256;
function approvedKey(k){
  return k===stateKey||(job!==null&&k===archiveKey())||(job!==null&&attempt!==null&&k===terminalKey())||
    (observed!==null&&k===namedKey());
}
const bucket={
  async get(k,...rest){assert(approvedKey(k),"out of scope get");return disk.get(k,...rest);},
  async head(k,...rest){assert(approvedKey(k),"out of scope head");return disk.head(k,...rest);},
  async put(k,value,...rest){
    if(k===stateKey){
      const s=JSON.parse(value);
      assert(s.requests.length===1&&s.requests[0].request_id===rid&&s.requests[0].fingerprint===fp,"unexpected new ledger request");
      if(job===null){
        assert(s.active?.state==="queued"&&id(s.active.id),"unexpected admission");
        job=s.active.id;
      }
      assert.equal(s.requests[0].id,job);
      if(s.active){
        assert.equal(s.active.id,job);
        assert.deepEqual(s.active.execution_manifest,expectedManifest);
        if(s.active.state==="running"){
          assert(id(s.active.attempt_id));
          assert(attempt===null||attempt===s.active.attempt_id,"second attempt");
          attempt=s.active.attempt_id;
        }else assert.equal(s.active.state,"queued");
      }else assert(s.past.length===1&&s.past[0].id===job&&s.past[0].attempt_id===attempt,"unexpected settled ledger");
    }
    assert(approvedKey(k),"out of scope put");
    return disk.put(k,value,...rest);
  },
};
globalThis.l1LoadWasi=async()=>({runWasi(actualCode,opt,b){
  assert.equal(b,bucket);
  assert(id(job)&&id(attempt)&&invocations===0,"one claimed guest only");
  assert.equal(actualCode,code);
  assert.equal(opt.fuel,fuel);
  assert.equal(opt.retain_result,true);
  assert.deepEqual(opt.outputs,options.outputs);
  for(const k of ["profile","dataset","datasets","datasetFiles","datasetBytes","projectFiles","workspaceFiles","dependencyFiles","dependency_ids","directoryFiles","directory_dependency_id","dependencyBootstrap","artifact","artifact_limit"]){
    assert.equal(opt[k],undefined,"forbidden extra input/option: "+k);
  }
  invocations++;
  const r=perGuest(actualCode,opt);
  if(r.exit_code===0&&r.termination===null&&r.output_bytes?.length===1&&r.output_bytes[0].name===name){
    const d=r.output_bytes[0].data;
    assert(d instanceof Uint8Array&&0<d.length&&d.length<=cap,"bounded actual guest output");
    scientific(d);
    observed={name,bytes:d.length,sha256:sha(d)};
  }
  return r;
}});
const call=(n,args,wait=forbid)=>callLocalMcp(worker,bucket,n,args,wait);
const q=await call("runner_submit_site_wasi",{request_id:rid,code,inputs:options},p=>tasks.push(p));
assert.equal(q.job_id,job);
assert.equal(q.state,"queued");
assert.equal(q.dispatch,"wait_until");
assert.deepEqual(q.execution_manifest,expectedManifest);
assert.equal(tasks.length,1);
const admission={
  request_id:rid,job_id:job,request_fingerprint:fp,expected_runtime_build:localBuild,
  source_sha256:pin.source,source_bytes:3735,input_sha256:pin.original,input_bytes:124,
  output_name:name,output_cap:cap,stage_sha256:stagePin,
};
const admissionRaw=save(join(run,"admission.json"),admission);
await Promise.all(tasks);
globalThis.l1LoadWasi=forbid;
assert(invocations===1&&id(attempt)&&observed!==null,"missing one successful measured invocation");
const r=await call("runner_result",{job_id:job});
assert.equal(r.state,"succeeded");
assert.equal(r.job_id,job);
assert.equal(r.attempt_id,attempt);
assert.equal(r.stop_observed,true);
assert.deepEqual(r.execution_manifest,expectedManifest);
const answer=r.result,n=answer?.binary_outputs?.[0];
assert(answer.exit_code===0&&answer.termination===null&&answer.stdout===""&&answer.stderr===""&&
  answer.stdout_truncated===false&&answer.stderr_truncated===false&&Number.isSafeInteger(answer.fuel_used)&&0<answer.fuel_used&&answer.fuel_used<=fuel,
  "unverified terminal/stdio/measurement");
assert(answer.binary_outputs.length===1&&n.dataset_id===n.sha256&&n.mime_type==="application/octet-stream");
assert.deepEqual({name:n.name,bytes:n.bytes,sha256:n.sha256},observed);
const keys=[stateKey,archiveKey(),terminalKey(),namedKey()].sort();
assert.equal(new Set(keys).size,4);
assert(events.every(e=>keys.includes(e.key)),"unexpected physical destination");
assert.deepEqual(readdirSync(objectsDir).sort(),keys.map(k=>sha(k)).sort());
const rawByKey=new Map(keys.map(k=>[k,bytes(join(objectsDir,sha(k)),256*1024)]));
const objects=keys.map(key=>({key,bytes:rawByKey.get(key).length,sha256:sha(rawByKey.get(key))}));
const terminal=json(rawByKey.get(terminalKey())),archive=json(rawByKey.get(archiveKey())),ledger=json(rawByKey.get(stateKey));
assert(terminal.job_id===job&&terminal.attempt_id===attempt&&terminal.stop_observed===true&&terminal.outcome.state==="succeeded");
assert.deepEqual(terminal.outcome.result,answer);
assert(archive.id===job&&archive.request_id===rid&&archive.fingerprint===fp&&archive.attempt_id===attempt&&
  archive.stop_observed===true&&archive.state==="succeeded"&&archive.finished_at===terminal.finished_at);
assert.deepEqual(archive.execution_manifest,expectedManifest);
assert.deepEqual(archive.result,answer);
assert(ledger.active===null&&ledger.past.length===1&&ledger.past[0].id===job&&
  ledger.requests.length===1&&ledger.requests[0].id===job&&ledger.requests[0].request_id===rid&&ledger.requests[0].fingerprint===fp);
assert.deepEqual(ledger.past[0].result,answer);
const raw=rawByKey.get(namedKey());
assert.equal(raw.length,observed.bytes);
assert.equal(sha(raw),observed.sha256);
const proof={
  schema:"lx.local.legacy178_physical_seal/v1",production:false,actual_wasi_runs:invocations,
  normal_stop:true,job_id:job,attempt_id:attempt,request_id:rid,request_fingerprint:fp,
  admission_sha256:sha(admissionRaw),runtime_build:localBuild,source_sha256:pin.source,source_bytes:3735,
  input_sha256:pin.original,input_bytes:124,stage_sha256:stagePin,
  wasm_sha256:pin.wasm,python_zip_sha256:pin.zip,
  object_count:objects.length,snapshot_sha256:sha(JSON.stringify(objects)),objects,output:observed,
  named_output_reads_by_writer:0,writer_direct_integrity_check_only:true,input_registrations:0,
  local_empty_ledger_bootstrap:true,external_calls:0,fuel_used:answer.fuel_used,
  archive_scope:"physical local disk stand-in only; stock held handler; no R2 or production claim",
};
const proofRaw=save(join(run,"proof.json"),proof);
console.log(JSON.stringify({proof_sha256:sha(proofRaw),admission_sha256:sha(admissionRaw),runs:invocations,output:observed,objects:4}));
