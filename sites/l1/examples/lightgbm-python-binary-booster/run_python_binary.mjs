// Original archived LX loader, one fresh guest per invocation. No hosted actions.
import assert from "node:assert/strict";
import {readFileSync, writeFileSync, mkdirSync, openSync, closeSync, fsyncSync} from "node:fs";
import {join, resolve} from "node:path";
import {pathToFileURL} from "node:url";
import {createHash} from "node:crypto";

const [mode,archive,manifestPath,rawPath,modulePath,fixtures,out,prior] = process.argv.slice(2);
assert((["preflight","fit"].includes(mode) && process.argv.length===9) ||
       (mode==="reload" && process.argv.length===10));
const sha=b=>createHash("sha256").update(b).digest("hex");
function pin(p,h) { const b=readFileSync(p); assert.equal(sha(b),h,p); return b; }
const profile={
  "python315-l1.zip": "6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276",
  "shim-candidate/runtime.mjs": "e549fe0e91cd3d6a0d76399a5d1e77589785e29cbf5d51d6cf1a3c86daa39ef3",
  "shim-candidate/shim/package.json": "4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c",
  "shim-candidate/shim/dist/debug.js": "a91848ee180529e2a60c05dfb9584cad19cd4e1c6f391fdb76a938bcae4c0328",
  "shim-candidate/shim/dist/fd.js": "9e82e1fc1bfd3e3573f64349dc42b4b624ed61d24e5c553f2bb4d041444f166c",
  "shim-candidate/shim/dist/fs_mem.js": "85dbc9e0ee784d9ff8b55452644e00bf7058e32355aab974f8b71d7d85772324",
  "shim-candidate/shim/dist/fs_opfs.js": "4b96aaeb5ac5986cf802cbf22b975c656682d22a38248160c96fc2ded5644869",
  "shim-candidate/shim/dist/index.js": "7e2fd52ee3f728bb0b1d6e449724e0f13e3d586bb25bde6e02a66366175b5605",
  "shim-candidate/shim/dist/strace.js": "ece435d3784d928d02bff4d015b7cb686f8c06de8536ff9f8ebc38a8f403a3be",
  "shim-candidate/shim/dist/wasi.js": "168eb977a826f75ab0c39f9322f78cc58dbd5b233019ad1d6a7e940af8a7c4aa",
  "shim-candidate/shim/dist/wasi_defs.js": "0db0f42ba330749a7b05095ea1fd0ff63fd2b30e84cead30fe4c28359d15f194"
};
assert.equal(process.version,"v24.24.0");
pin(process.execPath,"564f3d4289b0ce68b048c6ec3555e7b37154ff4419409c7f1319ab211609d9cd");
for (const [f,h] of Object.entries(profile)) pin(join(archive,f),h);
const zip=pin(join(archive,"python315-l1.zip"),profile["python315-l1.zip"]);
const manifestBytes=readFileSync(manifestPath);
const m=JSON.parse(manifestBytes);
const raw=pin(rawPath,m.raw_sha256), bytes=pin(modulePath,m.metered_sha256);
assert(raw.length<32*1024*1024 && bytes.length<32*1024*1024);

function memory(bin) {
  assert.equal(bin.subarray(0,8).toString("hex"),"0061736d01000000");
  let p=8;
  const leb=()=>{
    let n=0;
    for (let s=0;s<35;s+=7) {
      assert(p<bin.length);
      const b=bin[p++];
      if (s===28) assert(b<16);
      n+=(b&127)*2**s;
      if (b<128) return n;
    }
    throw Error("unterminated ULEB");
  };
  while (p<bin.length) {
    const id=bin[p++], n=leb(), end=p+n;
    assert(end<=bin.length);
    if (id===5) {
      assert.equal(leb(),1);
      assert.equal(leb(),1);  // Bounded wasm32, not shared.
      assert.equal(leb(),640);
      assert.equal(leb(),1536);
      assert.equal(p,end);
      return [640,1536];
    }
    p=end;
  }
  throw Error("missing memory");
}
const pages=memory(bytes);
assert.deepEqual(pages,memory(raw));
const module=await WebAssembly.compile(bytes);
const rawModule=await WebAssembly.compile(raw);
const base=await WebAssembly.compile(pin(join(archive,"upstream-src/build/out/l1-numpy-command.wasm"),
  "76e54299817b0315e9156f24534bf7e711d8cbc47d21d09a12b3300b5e104f8e"));
const imports=WebAssembly.Module.imports(module);
const names=imports.map(x=>x.name);
assert.deepEqual(imports,WebAssembly.Module.imports(rawModule));
assert.deepEqual([...names].sort(),WebAssembly.Module.imports(base).map(x=>x.name).sort());
assert.deepEqual(names,m.imports);
assert(imports.every(x=>x.module==="wasi_snapshot_preview1"&&x.kind==="function"));
const legacyDeniedSockets=names.filter(n=>n.startsWith("sock_")).sort();
// These existing CPython imports are routed into the unchanged archived loader's
// deny callbacks. No new import or transport capability is granted.
assert.deepEqual(legacyDeniedSockets,["sock_accept","sock_recv","sock_send","sock_shutdown"]);
const baseExports=WebAssembly.Module.exports(base);
assert.deepEqual(WebAssembly.Module.exports(rawModule),baseExports);
assert.deepEqual(WebAssembly.Module.exports(module),[...baseExports,{name:"__l1_remaining",kind:"global"}]);
const {createWasiRunner}=await import(pathToFileURL(resolve(archive,"shim-candidate/runtime.mjs")));
const run=createWasiRunner(module,new Uint8Array(zip));
const oracle=pin(join(fixtures,"binary_oracle.py"),m.oracle_sha256);
const fit=pin(join(fixtures,"fit_binary.py"),m.fit_sha256),
      replay=pin(join(fixtures,"reload_binary.py"),m.reload_sha256);
const train=pin(join(fixtures,"binary-train.csv"),m.train_sha256),
      heldout=pin(join(fixtures,"binary-holdout.csv"),m.heldout_sha256);
const regTrain=pin(join(fixtures,"penguins-train.csv"),
  "edeea1d0f5666731ab73b834af203142665acacd82e4fa9715954e0d52665716");
const regHeld=pin(join(fixtures,"penguins-heldout.csv"),
  "1ec74c51fe42c11588c50adbefa907d5c7eca19a77bb8829ded85dbba9dfb885");
const regModel=pin(join(fixtures,"regression-model.txt"),
  "8cd81da45b4705ea3bab77112494e4d77243b54eb1c0288e3485c4bf8644e6d2");
assert([train,heldout,regTrain,regHeld,regModel].every(b=>0<b.length&&b.length<=8192));
assert(oracle.length+Math.max(fit.length,replay.length)+2<=16*1024);
for (const f of [m.fit_fuel,m.reload_fuel]) assert(Number.isInteger(f)&&f>=1&&f<=150_000_000);
const admission={module_sha256:sha(bytes),raw_sha256:sha(raw),module_bytes:bytes.length,
  manifest_sha256:sha(manifestBytes),memory_pages:pages,imports:names,legacy_denied_sockets:legacyDeniedSockets,profile_sha256:sha(JSON.stringify(profile)),
  train_sha256:sha(train),heldout_sha256:sha(heldout),fit_sha256:sha(fit),reload_sha256:sha(replay),
  oracle_sha256:sha(oracle),regression_train_sha256:sha(regTrain),regression_heldout_sha256:sha(regHeld),
  regression_model_sha256:sha(regModel)};
if (mode==="preflight") {
  console.log(JSON.stringify({...admission,guest_started:false,status:"admission-only"},null,2));
} else {
  const files=[{name:"binary-holdout.csv",content:heldout.toString("ascii")},
               {name:"penguins-heldout.csv",content:regHeld.toString("ascii")}];
  let priorProof;
  if (mode==="fit") {
    files.push({name:"binary-train.csv",content:train.toString("ascii")},
               {name:"penguins-train.csv",content:regTrain.toString("ascii")});
  } else {
    const terminal=JSON.parse(readFileSync(join(prior,"terminal.json")));
    assert.equal(terminal.status,"PASS");
    assert.equal(terminal.stage,"fit");
    assert.equal(terminal.module_sha256,admission.module_sha256);
    assert.equal(terminal.manifest_sha256,admission.manifest_sha256);
    const model=pin(join(prior,"model.z85"),terminal.proof.transfer_sha256);
    const expected=pin(join(prior,"expected.json"),terminal.expected_sha256);
    priorProof=JSON.parse(expected);
    assert.equal(priorProof.transfer_sha256,sha(model));
    files.push({name:"model.z85",content:model.toString("ascii")},
               {name:"expected.json",content:expected.toString("ascii")},
               {name:"regression-model.txt",content:regModel.toString("ascii")});
  }
  mkdirSync(out,{mode:0o700});
  const save=(name,data)=>{
    const fd=openSync(join(out,name),"wx");
    try {writeFileSync(fd,data);fsyncSync(fd);} finally {closeSync(fd);}
  };
  const write=(name,value)=>save(name,JSON.stringify(value,null,2)+"\n");
  const fuel=mode==="fit"?m.fit_fuel:m.reload_fuel;
  write("started.json",{...admission,stage:mode,fuel,started_at_utc:new Date().toISOString(),max_invocations:1});
  const start=performance.now();
  let r;
  try {
    const code=oracle.toString("utf8")+"\n"+(mode==="fit"?fit:replay).toString("utf8");
    r=run(code,{fuel,workspaceFiles:files});
    const elapsed_ms=+(performance.now()-start).toFixed(3);
    assert.equal(r.exit_code,0);
    assert.equal(r.termination,null);
    assert.equal(r.stderr,"");
    assert(r.fuel_used>0 && r.fuel_used<fuel);
    const proof=JSON.parse(r.stdout);
    let expected_sha256;
    if (mode==="fit") {
      assert.deepEqual([proof.phase,proof.trees,proof.missing_rows,proof.synthetic_nan_visits,proof.negative_count],
        ["fit",6,5,2,13]);
      assert(proof.auc>=0.80 && proof.accuracy>=0.73 && proof.logloss<=0.9*proof.prior_logloss);
      assert(proof.confusion.length===4&&proof.confusion.reduce((a,b)=>a+b,0)===77);
      assert(proof.max_tree_oracle_error>=0&&proof.max_tree_oracle_error<=2e-12);
      assert.equal(proof.regression.score_sha256,"ad4c82a874f95e51020629d2860916a118ae9b4d506a38459ade2c9ab47d8023");
      assert.equal(proof.regression.leaf_sha256,"f7408b8e3a30d5aba972e6b66c5f6267784f17c24f22efc5878880881d6c3503");
      const model=Buffer.from(proof.model_z85,"ascii");
      assert(model.length>0 && model.length<3990 && proof.model_bytes>0 && proof.model_bytes<=65536);
      delete proof.model_z85;
      proof.transfer_sha256=sha(model);
      save("model.z85",model);
      const wanted=JSON.stringify(Object.fromEntries(
         ["trees","gain","splits","score_sha256","leaf_sha256","model_sha256","auc","accuracy","logloss",
          "prior_logloss","confusion","real_nan_visits","regression","transfer_sha256"].map(k=>[k,proof[k]])))+"\n";
      save("expected.json",wanted);
      expected_sha256=sha(wanted);
    } else {
      assert.equal(proof.phase,"reload");
      for (const name of ["trees","splits","score_sha256","leaf_sha256","model_sha256","auc","accuracy","logloss",
                          "prior_logloss","confusion","real_nan_visits","regression"])
        assert.deepEqual(proof[name],priorProof[name],name);
      assert(proof.max_tree_oracle_error>=0&&proof.max_tree_oracle_error<=2e-12);
      assert.equal(proof.gain.length,priorProof.gain.length);
      assert(proof.gain.every((a,i)=>Math.abs(a-priorProof.gain[i])<=
        Math.max(1e-8,1e-5*Math.max(Math.abs(a),Math.abs(priorProof.gain[i])))));
    }
    const terminal={...admission,stage:mode,status:"PASS",expected_sha256,proof,elapsed_ms,
      stdout_bytes:Buffer.byteLength(r.stdout),stdout_sha256:sha(r.stdout),fuel,fuel_used:r.fuel_used,stop_observed:true};
    write("terminal.json",terminal);
    console.log(JSON.stringify(terminal,null,2));
  } catch (e) {
    const terminal={...admission,stage:mode,status:"FAIL",error:String(e),stop_observed:!!r,
      result:r && {exit_code:r.exit_code,termination:r.termination,stderr:r.stderr,
        stdout_bytes:Buffer.byteLength(r.stdout),stdout_sha256:sha(r.stdout),fuel_used:r.fuel_used}};
    write("terminal.json",terminal);
    console.error(JSON.stringify(terminal,null,2));
    process.exitCode=1;
  }
}
