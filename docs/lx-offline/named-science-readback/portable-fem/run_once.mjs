/* One local stock v71 portable FEM / two named results. No live Sites or credentials. */
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {constants,closeSync,existsSync,fstatSync,fsyncSync,lstatSync,mkdirSync,openSync,readFileSync,readdirSync,realpathSync,writeFileSync} from "node:fs";
import {dirname,join,resolve} from "node:path";
import {fileURLToPath,pathToFileURL} from "node:url";

const [source,runtimeStage,stage,run]=process.argv.slice(2);
assert.equal(process.argv.length,6,"source pinned-runtime-stage new-project-stage new-run-root");
const adapter=fileURLToPath(new URL('../../named-poisson-readback/local_named_disk.mjs',import.meta.url));
const pin={
  worker:"570943835c17cf577b6be6a818dca82b9f8255cdc027fec1128763004d96d66c",
  adapter:"4f20d23108a794a8ac61a632b0064d0335eb6904e942aabca075397cf58d2026",
  project:"2175d81c09b1e9601d96f9be3b2cfcbd95f8fb7e1cd4e03b9f38342b1721e9be",
  meshio:"642ef78794107a42eaf94ea9f44ebd1000ac608c19988feedd35d695e6a6dcb7",
  config:"1f5ed032257be4740c5956d74e6593407db676f132b167079607ce0a4df85cfe",
  dep:"32f2cb282e8bee724e52d3bb3eac206c9115cb4c4b2e14dbf89ec8febc7ad3a5",
  wasm:"03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652",
  zip:"b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1",
  loader:"2bf406022e920be4e1ff72c6e8ae0edfd14808e1cba5fd07499b344ff575c880",
  shim:"699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9",
  spec:"305219367d0571dc66db6aa4c43e0c00d386f051813807bf8275d63701482a9b",
  referenceMesh:"f25a7e687de8a4fde7ba23b811a0516e3b4c2e094a89cedd5530a1e48ace5449",
};
const entry="lx_portable_fem_vtu";
const rid="legacy-portable-fem-named-local";
const outputs=[{name:"metrics",max_bytes:4096},{name:"mesh",max_bytes:262144}];
const sha=b=>createHash("sha256").update(b).digest("hex");
const isId=x=>/^[0-9a-f]{32}$/.test(x??"");
const isHash=x=>/^[0-9a-f]{64}$/.test(x??"");
function canonicalPath(p) {assert(p===resolve(p)&&p===realpathSync(p),"canonical path required");}
function bytes(file,max,size,hash){
  canonicalPath(file);
  const fd=openSync(file,constants.O_RDONLY|constants.O_NOFOLLOW);
  try {
    const before=fstatSync(fd);
    assert(before.isFile()&&before.size>0&&before.size<=max,"bounded regular file required");
    if(size!==undefined)assert.equal(before.size,size,"unexpected size");
    const raw=readFileSync(fd);
    assert.equal(raw.length,before.size,"unstable read size");
    if(hash!==undefined)assert.equal(sha(raw),hash,"digest mismatch");
    return raw;
  }finally{closeSync(fd);}
}
function syncDir(path){
  const fd=openSync(path,constants.O_RDONLY|constants.O_DIRECTORY|constants.O_NOFOLLOW);
  try{fsyncSync(fd);}finally{closeSync(fd);}
}
function save(path,obj){
  const data=Buffer.from(JSON.stringify(obj)+"\n");
  const fd=openSync(path,"wx",0o600);
  try{writeFileSync(fd,data);fsyncSync(fd);}finally{closeSync(fd);}
  syncDir(dirname(path));
  return data;
}
canonicalPath(source);canonicalPath(runtimeStage);canonicalPath(stage);canonicalPath(adapter);
assert(lstatSync(stage).isDirectory()&&(lstatSync(stage).mode&0o077)===0,"stage not private");
assert(run===resolve(run)&&!existsSync(run),"no replay and absolute new run root");
canonicalPath(dirname(run));
const project=bytes(join(stage,"project.zip"),256*1024,2159,pin.project);
const dependency=bytes(join(stage,"dependencies.zip"),256*1024,71156,pin.meshio);
const config=bytes(join(stage,"input-config.bin"),32,32,pin.config);
const directoryFile=join(runtimeStage,"directory.lxd");
const dep=bytes(directoryFile,622740,622740,pin.dep);
const wasm=bytes(join(runtimeStage,"python315-metered.wasm"),44926129,44926129,pin.wasm);
const zip=bytes(join(runtimeStage,"python315.zip"),17059767,17059767,pin.zip);
const loader=join(runtimeStage,"site-wasi-runtime.mjs");
bytes(loader,256*1024,undefined,pin.loader);
assert.deepEqual(bytes(join(runtimeStage,"shim/package.json"),64),Buffer.from('{"type":"module"}\n'));
const shimFiles=["debug.js","fd.js","fs_mem.js","fs_opfs.js","index.js","strace.js","tsconfig.tsbuildinfo","wasi.js","wasi_defs.js"];
const shim=shimFiles.map(n=>[n,sha(bytes(join(runtimeStage,"shim/dist",n),70086))]);
assert.equal(sha(JSON.stringify(shim)),pin.shim);
assert.deepEqual(readdirSync(join(runtimeStage,"shim/dist")).sort(),[...shimFiles].sort());
const spec=JSON.parse(bytes(join(runtimeStage,"runtime-archive.json"),170520,170520,pin.spec));
const plotPaths=Object.keys(spec.paths);
assert.equal(plotPaths.length,204);
assert(plotPaths.includes("matplotlibrc"));
const localNonPlotShape=Object.fromEntries(plotPaths.map(n=>[n,[0,0]]));
bytes(join(source,"research-runner.mjs"),256*1024,undefined,pin.worker);
bytes(join(source,"project-bundle.mjs"),256*1024,undefined,"8d57663b187c8299af2c88258e383137482b575c60cf6a96870d35bc293e2c13");
bytes(adapter,256*1024,7289,pin.adapter);
const {l1DirectoryFiles}=await import(pathToFileURL(join(source,"project-bundle.mjs")).href);
assert.equal(l1DirectoryFiles(dep).length,140);  // unmodified validator
const {callLocalMcp,loadPinnedWorker,openDiskProbeLog,stateKey}=await import(pathToFileURL(adapter).href);
const {createWasiRunner}=await import(pathToFileURL(loader).href);
const worker=await loadPinnedWorker(source);
const wasmRunner=createWasiRunner(new WebAssembly.Module(wasm),zip,new Uint8Array(),localNonPlotShape);
const localBuild=sha(JSON.stringify({profile:"lx.local.v71.poisson.named/v1",worker:pin.worker,wasm:pin.wasm,zip:pin.zip,loader:pin.loader,shim:pin.shim,non_plot:true}));
globalThis.l1BuildRuntimeDigest=localBuild;
globalThis.fetch=()=>{throw Error("local only");};

mkdirSync(run,{mode:0o700}); // atomic single reservation; retained on any interruption
syncDir(dirname(run));
const objectsDir=join(run,"objects");
mkdirSync(objectsDir,{mode:0o700});
save(join(run,"started.json"),{schema:"lx.local.portable_fem_named_start/v1",production:false,
  request_id:rid,runtime_build:localBuild,project_id:pin.project,dependency_id:pin.dep,
  only_new_named:true,config_id:pin.config,meshio_zip_id:pin.meshio,actual_wasi_runs_at_reservation:0,no_replay:true});
const {bucket:disk,events}=openDiskProbeLog(objectsDir);
const prefix="research-runner/v1/datasets/";
const key=prefix+pin.dep;
let directoryGets=0;
const checkedDep=()=>bytes(directoryFile,622740,622740,pin.dep);
const bucket={
  ...disk,
  async head(k){if(k!==key)return disk.head(k);const d=checkedDep();return {size:d.length,etag:pin.dep};},
  async get(k,opt){
    if(k!==key)return disk.get(k,opt);
    assert(opt===undefined,"fixed directory read only");
    const d=checkedDep();
    return {size:d.length,etag:pin.dep,body:new Blob([d]).stream()};
  },
  async put(k,...args){assert.notEqual(k,key,"directory is immutable");return disk.put(k,...args);}
};
const directoryGet=bucket.get;
bucket.get=async (k,opt)=>{if(k===key)directoryGets++;return directoryGet(k,opt);};
const tasks=[];
let invocations=0,observedOutputs=null;
const options={fuel:650000000,retain_result:true,directory_dependency_id:pin.dep,dependency_ids:[pin.meshio],
  datasets:[{name:"config",dataset_id:pin.config,offset:0,length:32,sha256:pin.config}],outputs};
globalThis.l1LoadWasi=async()=>({runWasi(code,opt,b){
  assert.equal(b,bucket);
  assert.equal(invocations,0,"one guest only");
  assert.equal(opt.fuel,options.fuel);
  assert.deepEqual(opt.outputs,options.outputs);
  assert.equal(opt.projectFiles?.length,1);
  assert.equal(sha(opt.projectFiles[0].data),pin.project);
  assert.equal(opt.directoryFiles?.length,140);
  assert.equal(opt.dependencyFiles?.length,1);
  assert.equal(sha(opt.dependencyFiles[0].data),pin.meshio);
  assert.equal(opt.datasetFiles?.length,1);
  assert.equal(opt.datasetFiles[0].name,"config");
  assert.equal(sha(opt.datasetFiles[0].data),pin.config);
  assert.equal(opt.workspaceFiles,undefined);
  assert.equal(opt.artifact,undefined);
  invocations++;
  const r=wasmRunner(code,opt);
  if(r.exit_code===0&&r.termination===null&&r.output_bytes?.length===outputs.length){
    observedOutputs=r.output_bytes.map(({name,data},i)=>{
      assert.equal(name,outputs[i].name);
      return {name,bytes:data.length,sha256:sha(data)};
    });
  }
  return r;
}});
const forbid=()=>{throw Error("unreserved dispatch");};
const call=(n,args,wait=forbid)=>callLocalMcp(worker,bucket,n,args,wait);
for(const [id,raw] of [[pin.project,project],[pin.meshio,dependency],[pin.config,config]]){
  const registered=await call("runner_dataset_put",{base64:raw.toString("base64"),expected_sha256:id});
  assert.equal(registered.dataset_id,id);
  assert.equal(registered.bytes,raw.length);
}
const q=await call("runner_project_run",{request_id:rid,project_id:pin.project,entry_module:entry,argv:[],inputs:options},p=>tasks.push(p));
assert.equal(q.state,"queued");
assert(isId(q.job_id)&&isHash(q.execution_manifest?.request_fingerprint));
assert.equal(q.execution_manifest.runtime_build,localBuild);
assert.equal(tasks.length,1);
const admission={request_id:rid,job_id:q.job_id,request_fingerprint:q.execution_manifest.request_fingerprint,expected_runtime_build:localBuild,project_id:pin.project};
const admissionRaw=save(join(run,"admission.json"),admission);
await Promise.all(tasks);
globalThis.l1LoadWasi=forbid;
const result=await call("runner_result",{job_id:q.job_id});
const actual=result.result,manifest=result.execution_manifest;
const n=actual?.binary_outputs;
assert.equal(invocations,1);
assert.equal(directoryGets,1);
assert.equal(result.state,"succeeded");
assert.equal(result.job_id,q.job_id);
assert(isId(result.attempt_id));
assert.equal(result.stop_observed,true);
assert.equal(manifest.runtime_build,localBuild);
assert.equal(manifest.request_fingerprint,admission.request_fingerprint);
assert.deepEqual(manifest.project,{project_id:pin.project,entry_module:entry,argv:[]});
assert.equal(manifest.directory_dependency_id,pin.dep);
assert.equal(manifest.result_retention,"archived");
assert.deepEqual(manifest.outputs,outputs.map(x=>({...x,mime_type:"application/octet-stream"})));
assert.deepEqual(manifest.dependency_ids,[pin.meshio]);
assert.deepEqual(manifest.datasets,[{name:"config",dataset_id:pin.config,offset_bytes:0,length_bytes:32,sha256:pin.config}]);
assert(actual.exit_code===0&&actual.termination===null&&actual.stdout===""&&actual.stderr===""&&actual.stdout_truncated===false&&actual.stderr_truncated===false&&Number.isSafeInteger(actual.fuel_used)&&0<actual.fuel_used&&actual.fuel_used<=options.fuel,"unverified termination/capture");
assert.equal(n.length,outputs.length);
assert.deepEqual(n.map(({name,bytes,sha256,mime_type,dataset_id},i)=>{
  assert(name===outputs[i].name&&mime_type==="application/octet-stream"&&dataset_id===sha256&&isHash(sha256)
    &&Number.isSafeInteger(bytes)&&bytes>0&&bytes<=outputs[i].max_bytes,"invalid named output");
  return {name,bytes,sha256};
}),observedOutputs);
const archive="research-runner/v1/archived-result/"+q.job_id+".json";
const terminal="research-runner/v1/terminal/"+q.job_id+"/"+result.attempt_id+".json";
const keys=[stateKey,archive,terminal,prefix+pin.project,prefix+pin.meshio,prefix+pin.config,...n.map(x=>prefix+x.sha256)].sort();
assert.equal(new Set(keys).size,8);
assert.deepEqual(readdirSync(objectsDir).sort(),keys.map(k=>sha(k)).sort());
const objects=keys.map(key=>{
  const raw=bytes(join(objectsDir,sha(key)),256*1024);
  return {key,bytes:raw.length,sha256:sha(raw)};
});
for(const x of n){
  const physical=objects.find(o=>o.key===prefix+x.sha256);
  assert(physical.sha256===x.sha256&&physical.bytes===x.bytes,"wrong actual named object");
}
const expectedAbsentIndex="research-runner/v3/dataset-index/"+pin.config+".json";
assert(events.every(e=>keys.includes(e.key)||(e.key===expectedAbsentIndex&&e.op==="get"&&e.present===false)),"unexpected disk destination");
const ledger=JSON.parse(bytes(join(objectsDir,sha(stateKey)),256*1024));
assert(ledger.active===null&&ledger.past.length===1&&ledger.past[0].id===q.job_id&&ledger.requests.length===1,
  "not a settled one-job physical ledger");
checkedDep(); // separate immutable artifact, not a writer item
const proof={schema:"lx.local.portable_fem_physical_seal/v1",production:false,actual_wasi_runs:invocations,
  normal_stop:true,job_id:q.job_id,attempt_id:result.attempt_id,admission_sha256:sha(admissionRaw),
  runtime_build:localBuild,object_count:objects.length,snapshot_sha256:sha(JSON.stringify(objects)),objects,
  outputs:observedOutputs,directory:{bytes:622740,sha256:pin.dep,leaves:140},
  input:{name:"config",bytes:32,sha256:pin.config},
  meshio_dependency:{bytes:71156,sha256:pin.meshio},
  fuel_used:actual.fuel_used,old_wasi_vtu_bytes_match:n[1].bytes===2420&&n[1].sha256===pin.referenceMesh,
  archive_scope:"physical local disk, stand-in only; non-plot; existing stock handler; no P0 or R2 claim",
  named_output_reads_by_writer:0,external_calls:0};
const proofRaw=save(join(run,"proof.json"),proof);
console.log(JSON.stringify({proof_sha256:sha(proofRaw),admission_sha256:sha(admissionRaw),
  runs:invocations,outputs:observedOutputs,prior_vtu_bytes_match:proof.old_wasi_vtu_bytes_match,objects:8}));
