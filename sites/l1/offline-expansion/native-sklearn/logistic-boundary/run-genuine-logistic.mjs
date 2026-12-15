// One offline acceptance probe of genuine sklearn LogisticRegression on a new synthetic fixture. Refuses a changed pair before compilation.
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
assert.equal(source.length,2550);
assert.equal(sha(source),"dcd89adce004a862f8231cd2417863c596f52d85e65cc799d64e5a1dc6940d74");

const datasetBytes=readFileBounded(datasetPath,8192);
assert.equal(datasetBytes.length,174);
assert.equal(sha(datasetBytes),"4ec8646cde7effb0400db935d0ba4d10be5772dbc3274f6b8a44b6198e9189ce");
const oracleBytes=readFileBounded(oraclePath,8192);
assert.equal(oracleBytes.length,328);
assert.equal(sha(oracleBytes),"729929b0da303512f68d6b4b51c76b67747a82c46383039365be1d609c594779");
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
  scope:"one bounded local genuine LogisticRegression public export and guarded internal-import diagnostic on immutable reviewed v59 pair; new synthetic fixture, not a historical or hosted run",
  candidate_wasm:KMEANS_WASM_PIN,python_overlay:KMEANS_OVERLAY_PIN,source_sha256:sha(source),
  identity_gate_sha256:sha(gate),runtime_sha256:sha(runtime),fuel_limit:fuel,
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
const started=Date.now();
let obs;
try {
  obs=run(source.toString("utf8"),{fuel,datasetBytes});
} catch(e) {
  persist({...base,guest_calls:1,status:"HOST_EXCEPTION_AFTER_GUEST_CALL",duration_ms:Date.now()-started,detail:String(e)});
  process.exitCode=1;
}
if(obs){
  let p=null, failure=null;
  let status="TERMINAL_FAIL";
  function near(a,b,atol){
    assert.ok(Number.isFinite(a) && Math.abs(a-b)<=atol,"numerical oracle mismatch");
  }
  try{
    assert.ok(obs.fuel_used>0 && obs.fuel_used<=fuel);
    assert.equal(obs.termination,null);
    assert.equal(obs.stderr,"");
    p=JSON.parse(obs.stdout);
    assert.equal(p.platform,"wasi");
    assert.equal(p.sklearn,"1.9.1");
    if(obs.exit_code===31 && p.public_export===false && p.fit_run===false){
      assert.equal(p.public_export_error.type,"ImportError");
      assert.ok(["ImportError","ModuleNotFoundError"].includes(p.private_diagnostic_import_error.type));
      status="TERMINAL_BLOCKED_IMPORT";
      failure=p.public_export_error.message;
    } else {
      assert.ok([0,33].includes(obs.exit_code),"fit not reached or failed");
      assert.equal(p.fit_run,true);
      assert.equal(p.estimator_module,"sklearn.linear_model._logistic");
      assert.deepEqual(p.classes,[0,1]);
      assert.deepEqual(p.heldout_labels,oracle.heldout_labels);
      assert.equal(p.coef.length,2);
      assert.equal(p.probability_class_1.length,6);
      near(p.intercept,oracle.intercept,oracle.coefficient_tolerance);
      p.coef.forEach((v,i)=>near(v,oracle.coef[i],oracle.coefficient_tolerance));
      p.probability_class_1.forEach((v,i)=>near(v,oracle.probability_class_1[i],oracle.probability_tolerance));
      status=obs.exit_code===0 && p.public_export===true?"TERMINAL_PASS":"TERMINAL_PRIVATE_ONLY";
    }
  }catch(e){failure=e.message;}
  persist({...base,status,guest_calls:1,fit_observed:p?.fit_run===true,
    duration_ms:Date.now()-started,exit_code:obs.exit_code,termination:obs.termination,fuel_used:obs.fuel_used,
    stdout_bytes:Buffer.byteLength(obs.stdout),stderr_bytes:Buffer.byteLength(obs.stderr),
    stdout_sha256:sha(obs.stdout),stderr_sha256:sha(obs.stderr),stdout:obs.stdout,stderr:obs.stderr,
    admitted_result:p,acceptance_error:failure});
  if(status!=="TERMINAL_PASS")process.exitCode=1;
}
