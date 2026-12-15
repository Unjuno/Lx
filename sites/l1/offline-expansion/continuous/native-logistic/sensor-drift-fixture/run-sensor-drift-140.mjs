// One bounded independent sensor-drift research acceptance on the exact offline 140 profile. Refuses a changed pair before compilation.
import assert from "node:assert/strict";
import {readFileSync,statSync,writeFileSync,closeSync,constants,fstatSync,openSync,readSync} from "node:fs";
import {createHash} from "node:crypto";
import {join,resolve} from "node:path";
import {pathToFileURL} from "node:url";

const [root,sourcePath,wasmPath,overlayPath,staticReceiptPath,datasetPath,oraclePath,receiptPath] = process.argv.slice(2);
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


const candidateNative=Object.freeze({bytes:58285865,sha256:"909985cec2a01ca8dbfdc8edea75c32d379bd9c5f7aef51e02e817df8cb74953"});
const candidatePython=Object.freeze({bytes:33486304,sha256:"21d21bed218b8895e3ff289abbcf2fca1254989e3f7ebc84104f5c3beb90be56"});
function readVerifiedPairMember(path,pin){
  const fd=openSync(path,constants.O_RDONLY|constants.O_NONBLOCK|constants.O_NOFOLLOW);
  try {
    const symbol=fstatSync(fd,{bigint:true});
    assert.ok(symbol.isFile(),"not a regular paired input");
    assert.equal(symbol.size,BigInt(pin.bytes));
    const bytes=Buffer.allocUnsafe(pin.bytes);
    for(let offset=0;offset<bytes.length;){
      const n=readSync(fd,bytes,offset,Math.min(1<<20,bytes.length-offset),offset);
      assert.ok(n>0,"truncated paired input");
      offset+=n;
    }
    assert.equal(readSync(fd,Buffer.allocUnsafe(1),0,1,bytes.length),0);
    const after=fstatSync(fd,{bigint:true});
    assert.deepEqual([after.size,after.ctimeNs,after.mtimeNs],[symbol.size,symbol.ctimeNs,symbol.mtimeNs]);
    assert.equal(sha(bytes),pin.sha256,"exact paired artifact identity");
    return bytes;
  } finally { closeSync(fd); }
}
const staticReceipt=readFileBounded(staticReceiptPath,16384);
assert.equal(sha(staticReceipt),"deeacaef6b6dc8e722a5cc93fcf648f7a1b4c0e0414aa6f250724802a2cc4434");
const prior=JSON.parse(staticReceipt);
assert.equal(prior.metered_candidate_sha256,candidateNative.sha256);
assert.equal(prior.identical_typed_imports,43);
assert.equal(prior.exact_lx_guard,true);
assert.deepEqual(prior.same_memory_min_max_pages,[640,1536]);
assert.equal(prior.runtime_fuel_cap_unchanged_by_candidate,650000000);
assert.equal(prior.guest_starts,0);
const wasm=readVerifiedPairMember(wasmPath,candidateNative);
const pythonZip=readVerifiedPairMember(overlayPath,candidatePython);
const source=readFileBounded(sourcePath,8192);
assert.equal(source.length,2974);
assert.equal(sha(source),"079f34e867e1123d82607674aa6a65f880aaf8923a8429eea9eb87386b60d06c");

const datasetBytes=readFileBounded(datasetPath,32*1024);
assert.equal(datasetBytes.length,17361);
assert.equal(sha(datasetBytes),"21f6edc38a9bec300a6978d28cdda139662f465887401f41f7005d83c5676a4d");
const oracleBytes=readFileBounded(oraclePath,8192);
assert.equal(oracleBytes.length,2248);
assert.equal(sha(oracleBytes),"52b871084a78886edc64096e0be43a071267940166b686b1e323b4703a5c349d");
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
  scope:"one bounded local genuine scikit-learn L-BFGS-B research fit on 192 dense training and 64 later-batch heldout sensor rows; no small-canary rerun or hosted run",
  candidate_wasm:candidateNative,python_overlay:candidatePython,source_sha256:sha(source),
  preflight_static_receipt_sha256:sha(staticReceipt),runtime_sha256:sha(runtime),fuel_limit:fuel,
  dataset_bytes:datasetBytes.length,dataset_sha256:sha(datasetBytes),oracle_sha256:sha(oracleBytes),
  memory_initial_pages:memory[2],memory_max_bytes:memory[3]*65536,
};

const wasmModule=await WebAssembly.compile(wasm);
assert.equal(WebAssembly.Module.imports(wasmModule).length,43);
assert.deepEqual(WebAssembly.Module.exports(wasmModule),[{name:"memory",kind:"memory"},{name:"_start",kind:"function"},{name:"__l1_remaining",kind:"global"}]);
const {createWasiRunner}=await import(pathToFileURL(resolve(root,"site-wasi-runtime.mjs")));
const unusedPlotAssets={matplotlibrc:[0,0]};
for(let i=0;i<203;i++)unusedPlotAssets["unused"+i]=[0,0];
const run=createWasiRunner(wasmModule,pythonZip,new Uint8Array(),unusedPlotAssets);
function persist(record){
  const json=JSON.stringify(record,null,2)+"\n";
  writeFileSync(receiptPath,json,{flag:"wx",mode:0o600});
  process.stdout.write(json);
}
writeFileSync(receiptPath+".called",JSON.stringify({started:true,guest_limit:1,wasm:candidateNative.sha256,zip:candidatePython.sha256})+"\n",{flag:"wx",mode:0o600});
const started=Date.now();
let obs;
try {
  obs=run(source.toString("utf8"),{fuel,datasetBytes});
} catch(e) {
  persist({...base,guest_calls:1,status:"HOST_EXCEPTION_AFTER_GUEST_CALL",duration_ms:Date.now()-started,detail:String(e)});
  process.exitCode=1;
}
if(obs){
  const lines=obs.stdout.split("\n").filter(Boolean);
  const stages=lines.filter(x=>/^LX_DRIFT_PHASE:[a-z_]+$/.test(x)).map(x=>x.split(":")[1]);
  const payload=lines.filter(x=>!x.startsWith("LX_DRIFT_PHASE:"));
  const sequence=["public_and_native_ready","fit_begin","fit_complete","heldout_complete"];
  let result=null,error=null,differences={};
  const check=(name,x,y,tol)=>{
    const e=Math.abs(x-y);
    assert.ok(Number.isFinite(e)&&e<=tol,JSON.stringify({name,actual:x,reference:y,max_abs:tol}));
    differences[name]=e;
  };
  try{
    assert.deepEqual(stages,sequence);
    assert.equal(obs.exit_code,0);
    assert.equal(obs.termination,null);
    assert.equal(obs.stderr,"");
    assert.ok(obs.fuel_used>0&&obs.fuel_used<=fuel);
    assert.equal(payload.length,1);
    result=JSON.parse(payload[0]);
    const p=result;
    assert.equal(p.platform,"wasi");assert.equal(p.sklearn,"1.9.1");
    assert.equal(p.estimator_module,"sklearn.linear_model._logistic");
    assert.equal(p.loss_origin,"built-in");assert.equal(p.solver_origin,"built-in");
    assert.equal(p.optimizer_module,"scipy.optimize._minimize");
    assert.deepEqual(p.classes,[0,1]);assert.ok(p.iterations[0]>0&&p.iterations[0]<=80);
    assert.equal(p.train_positive,oracle.train_positive);
    assert.equal(p.heldout_positive,oracle.heldout_positive);
    assert.deepEqual(p.heldout.labels,oracle.heldout.labels);
    assert.deepEqual(p.heldout.confusion,oracle.heldout.confusion);
    assert.equal(p.coef.length,6);assert.equal(p.probabilities_class_1.length,64);
    check("intercept",p.intercept,oracle.intercept,oracle.tolerance.coef_abs);
    check("mean_objective",p.mean_regularized_objective,oracle.train_mean_regularized_objective,oracle.tolerance.mean_objective_abs);
    for(let i=0;i<6;i++)check("coef_"+i,p.coef[i],oracle.coef[i],oracle.tolerance.coef_abs);
    let maxProb=0;
    for(let i=0;i<64;i++){
      const delta=Math.abs(p.probabilities_class_1[i]-oracle.probabilities_class_1[i]);
      assert.ok(Number.isFinite(delta)&&delta<=oracle.tolerance.probability_abs,"held-out probability "+i);
      maxProb=Math.max(maxProb,delta);
    }
    differences.max_heldout_probability=maxProb;
    for(const k of ["accuracy","auc","brier","log_loss"])check(k,p.heldout[k],oracle.heldout[k],oracle.tolerance[k+"_abs"]);
  }catch(e){error=obs.termination??(obs.stderr||e.message);}
  const status=error?"TERMINAL_FAIL":"TERMINAL_PASS";
  persist({...base,status,guest_calls:1,stages_observed:stages,
    fit_observed:stages.includes("fit_complete"),predicted:stages.includes("heldout_complete"),
    duration_ms:Date.now()-started,exit_code:obs.exit_code,termination:obs.termination,fuel_used:obs.fuel_used,
    fuel_headroom:fuel-obs.fuel_used,measured_errors:differences,
    stdout_bytes:Buffer.byteLength(obs.stdout),stderr_bytes:Buffer.byteLength(obs.stderr),
    stdout_sha256:sha(obs.stdout),stderr_sha256:sha(obs.stderr),
    stdout:obs.stdout,stderr:obs.stderr,admitted_result:result,acceptance_error:error});
  if(status!=="TERMINAL_PASS")process.exitCode=1;
}
