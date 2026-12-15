// One offline instrumented execution of the already verified held-out KMeans workflow. Refuses a changed pair before compilation.
import assert from "node:assert/strict";
import {readFileSync,statSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {join,resolve} from "node:path";
import {pathToFileURL} from "node:url";

const [root,sourcePath,wasmPath,overlayPath,gatePath,datasetPath,oraclePath,receiptPath] = process.argv.slice(2);
assert.equal(process.argv.length,10);
const sha = bytes => createHash("sha256").update(bytes).digest("hex");
function readFileBounded(full,max){
  const n=statSync(full).size;
  assert.ok(n>0 && n<=max);
  const b=readFileSync(full);
  assert.equal(b.length,n);
  return b;
}
const read=(file,max)=>readFileBounded(join(root,file),max);
const runtime=read("site-wasi-runtime.mjs",64*1024);
assert.equal(sha(runtime),"a457750026b2f1e8cad2ab8f707895e7ea2d267415ec9066a1b9dea940a1bb83");
const pins = {
  "index.js":"7e2fd52ee3f728bb0b1d6e449724e0f13e3d586bb25bde6e02a66366175b5605",
  "wasi.js":"168eb977a826f75ab0c39f9322f78cc58dbd5b233019ad1d6a7e940af8a7c4aa",
  "wasi_defs.js":"0db0f42ba330749a7b05095ea1fd0ff63fd2b30e84cead30fe4c28359d15f194",
  "fd.js":"9e82e1fc1bfd3e3573f64349dc42b4b624ed61d24e5c553f2bb4d041444f166c",
  "fs_mem.js":"85dbc9e0ee784d9ff8b55452644e00bf7058e32355aab974f8b71d7d85772324",
  "fs_opfs.js":"4b96aaeb5ac5986cf802cbf22b975c656682d22a38248160c96fc2ded5644869",
  "debug.js":"a91848ee180529e2a60c05dfb9584cad19cd4e1c6f391fdb76a938bcae4c0328",
  "strace.js":"ece435d3784d928d02bff4d015b7cb686f8c06de8536ff9f8ebc38a8f403a3be",
};
for(const [name,digest] of Object.entries(pins)){
  assert.equal(sha(read("shim/dist/"+name,256*1024)),digest,name);
}

const gate=readFileBounded(gatePath,4096);
assert.equal(sha(gate),"6965c606b6e6af3f07ede3be1cd3779bb5a51178b28189013fc9f54d55027732");
const {readVerifiedKMeansOverlayPair,KMEANS_OVERLAY_PIN,KMEANS_WASM_PIN}=await import("data:text/javascript;base64,"+gate.toString("base64"));
const {pythonZip,wasm}=readVerifiedKMeansOverlayPair(overlayPath,wasmPath);
assert.equal(KMEANS_OVERLAY_PIN.sha256,"12b6144deae974f6a89187b250455fdf76fb45093639d92ce83692579246decf");
assert.equal(KMEANS_WASM_PIN.sha256,"0dbcff23143643751e658dc87a10aa9f998667e7c7644a226de20903072a0819");
const source=readFileBounded(sourcePath,8192);
assert.equal(source.length,2485);
assert.equal(sha(source),"7bb5326d973b1115c11c1f3ae58f472b077d8328ed9007dcec3939fb97536ec4");

const unchanged=source.toString("utf8").replace(/^print\("LX_KMEANS_FUEL:[0-9]{2}", flush=True\)\n/gm,"");
assert.equal(sha(unchanged),"9b2c5d6078c1f1ed16650af9e0d2cfb98d82603e108eafa0eff05535986c8ddc");
const datasetBytes=readFileBounded(datasetPath,8192);
assert.equal(datasetBytes.length,456);
assert.equal(sha(datasetBytes),"fcc2a014ed5d4330518021dd6949e6edeb859a90efcd56831629655e06de7785");
const oracleBytes=readFileBounded(oraclePath,8192);
assert.equal(oracleBytes.length,1245);
assert.equal(sha(oracleBytes),"b9eed9349a870df2df76383855ad155fa460b77659bd4a511b73bef279cefee3");
const oracle=JSON.parse(oracleBytes);
function sizeAt(p){
  let n=0;
  for(let i=0;i<5;i++){
    assert.ok(p+i<wasm.length,"truncated Leb128");
    const b=wasm[p+i];
    n+=(b&127)*2**(7*i);
    if(b<128){assert.ok(n<=0xffffffff);return [n,p+i+1];}
  }
  throw Error("overlong Leb128");
}
assert.ok(wasm.subarray(0,8).equals(Buffer.from([0,97,115,109,1,0,0,0])));
const memory=[];
for(let p=8;p<wasm.length;){
  const section=wasm[p++];
  const [bytes,start]=sizeAt(p);
  p=start+bytes;
  assert.ok(p<=wasm.length);
  if(section===5){
    let h=start;
    for(let i=0;i<4;i++){const [value,next]=sizeAt(h);memory.push(value);h=next;}
    assert.equal(h,p);
  }
}
assert.deepEqual(memory,[1,1,640,1536],"original bounded guest memory");
const fuel=650_000_000;
const base={
  scope:"one local marker-only KMeans held-out fuel attribution; meter never changed and no original four-point or hosted run",
  candidate_wasm:KMEANS_WASM_PIN,python_overlay:KMEANS_OVERLAY_PIN,source_sha256:sha(source),
  identity_gate_sha256:sha(gate),runtime_sha256:sha(runtime),fuel_limit:fuel,
  dataset_bytes:datasetBytes.length,dataset_sha256:sha(datasetBytes),oracle_sha256:sha(oracleBytes),
  memory_initial_pages:memory[2],memory_max_bytes:memory[3]*65536,
};

const wasmModule=await WebAssembly.compile(wasm);
assert.equal(WebAssembly.Module.imports(wasmModule).length,43);
assert.deepEqual(WebAssembly.Module.exports(wasmModule),[{name:"memory",kind:"memory"},{name:"_start",kind:"function"},{name:"__l1_remaining",kind:"global"}]);

const patch=(s,a,b)=>{
  assert.ok(s.includes(a) && s.indexOf(a)===s.lastIndexOf(a),"observer anchor drift");
  return s.replace(a,()=>b);
};
let observedRuntime=runtime.toString("utf8");
observedRuntime=patch(observedRuntime,"'./shim/dist/index.js'",JSON.stringify(pathToFileURL(resolve(root,"shim/dist/index.js")).href));
observedRuntime=patch(observedRuntime,"function collect(limit){","function collect(limit,onChunk){");
observedRuntime=patch(observedRuntime,"new ConsoleStdout(buffer=>{const n=","new ConsoleStdout(buffer=>{onChunk?.(buffer);const n=");
observedRuntime=patch(observedRuntime,"const out=collect(4000),err=collect(2000);",`
  const samples=[];
  const phaseDecoder=new TextDecoder();
  let partial="",seen=0;
  const out=collect(4000,buffer=>{
    seen+=buffer.length;
    if(seen>4000)return;
    partial+=phaseDecoder.decode(buffer,{stream:true});
    let end;
    while((end=partial.indexOf("\\n"))!==-1){
      const line=partial.slice(0,end);
      partial=partial.slice(end+1);
      if(/^LX_KMEANS_FUEL:[0-9]{2}$/.test(line)){
        samples.push({phase:line.slice(-2),used:fuel-wasi.inst.exports.__l1_remaining.value});
      }
    }
  }),err=collect(2000);`);
observedRuntime=patch(observedRuntime,"return {exit_code,stdout:out.text(),","return {exit_code,fuel_samples:samples,stdout:out.text(),");
base.observer_runtime_sha256=sha(observedRuntime);
const {createWasiRunner}=await import("data:text/javascript;base64,"+Buffer.from(observedRuntime).toString("base64"));
const unusedPlotAssets={matplotlibrc:[0,0]};
for(let i=0;i<203;i++)unusedPlotAssets["unused"+i]=[0,0];
const run=createWasiRunner(wasmModule,pythonZip,new Uint8Array(),unusedPlotAssets);
function persist(record){
  const json=JSON.stringify(record,null,2)+"\n";
  writeFileSync(receiptPath,json,{flag:"wx",mode:0o600});
  process.stdout.write(json);
}
const started=Date.now();
let obs;
try {
  obs=run(source.toString("utf8"),{fuel,datasetBytes});
} catch(e) {
  persist({...base,guest_calls:1,status:"HOST_EXCEPTION_AFTER_GUEST_CALL",duration_ms:Date.now()-started,detail:String(e)});
  process.exitCode=1;
}
if(obs){
  const clean=obs.stdout.replace(/^LX_KMEANS_FUEL:[0-9]{2}\n/gm,"");
  const checkpoints=obs.fuel_samples;
  const phases=["boot_parse_first_marker","adjacent_marker_control","stdlib_imports_and_platform_check","numpy_import","sklearn_base_import","sklearn_cluster_import","metadata_and_dataset_preparation","KMeans_constructor_and_fit","KMeans_predict","result_JSON_and_last_marker","process_finalize"];
  const baselineFuel=568638039;
  let failure=null,intervals=null;
  try {
    assert.equal(obs.exit_code,0,"nonzero guest exit");
    assert.equal(obs.termination,null);
    assert.equal(obs.stderr,"");
    assert.ok(obs.fuel_used>0 && obs.fuel_used<=fuel);
    assert.equal(Buffer.byteLength(clean),382);
    assert.equal(sha(clean),"c142f9414524bf7209413600ce803d766f7e03531600ef806b8b8cbeaefebef7");
    assert.deepEqual(checkpoints.map(x=>x.phase),["00","01","02","03","04","05","06","07","08","09"]);
    const positions=[0,...checkpoints.map(x=>x.used),obs.fuel_used];
    assert.ok(positions.every((n,i)=>Number.isSafeInteger(n)&&n>=0&&n<=fuel&&(!i||n>=positions[i-1])));
    intervals=Object.fromEntries(phases.map((name,i)=>[name,positions[i+1]-positions[i]]));
    assert.equal(Object.values(intervals).reduce((sum,x)=>sum+x,0),obs.fuel_used);
    const p=JSON.parse(clean);
    assert.equal(p.platform,"wasi");
    assert.equal(p.estimator,"sklearn.cluster.KMeans");
    assert.equal(p.estimator_module,"sklearn.cluster._kmeans");
    assert.equal(p.sklearn,"1.9.1");
    assert.equal(p.scikit_learn_distribution,null);
    assert.equal(p.lloyd_kernel,"built-in");
    assert.deepEqual(p.centers,oracle.centers);
    assert.deepEqual(p.training_labels,oracle.training_labels);
    assert.deepEqual(p.predictions,oracle.predictions);
    assert.equal(p.inertia,oracle.inertia);
  } catch(e) {
    failure=e.message;
  }
  persist({...base,guest_calls:1,status:failure?"TERMINAL_FAIL":"TERMINAL_PASS",
    duration_ms:Date.now()-started,exit_code:obs.exit_code,termination:obs.termination,fuel_used:obs.fuel_used,
    baseline_uninstrumented_fuel:baselineFuel,delta_vs_baseline:obs.fuel_used-baselineFuel,
    baseline_uninstrumented_headroom:fuel-baselineFuel, fuel_checkpoints:checkpoints, phase_fuel:intervals,
    regular_stdout_bytes:Buffer.byteLength(clean),stderr_bytes:Buffer.byteLength(obs.stderr),
    regular_stdout_sha256:sha(clean),instrumented_stdout_sha256:sha(obs.stdout),stderr_sha256:sha(obs.stderr),
    regular_stdout:clean,stderr:obs.stderr,acceptance_error:failure});
  if(failure) process.exitCode=1;
}
