// Archived LX only. "preflight" compiles the modules for inspection but never starts a guest.
import assert from "node:assert/strict";
import {readFileSync, writeFileSync, mkdirSync, fsyncSync, openSync, closeSync} from "node:fs";
import {join, resolve} from "node:path";
import {pathToFileURL} from "node:url";
import {createHash} from "node:crypto";

const [mode,archive,rawPath,modulePath,manifestPath,oraclePath,fixtures,out,which] = process.argv.slice(2);
assert((mode === "preflight" && process.argv.length === 10) ||
       (mode === "run-once" && process.argv.length === 11 && ["0","1"].includes(which)));
const sha = b => createHash("sha256").update(b).digest("hex");
const profile = {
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
const check = (path,digest) => {
  const b = readFileSync(path);
  assert.equal(sha(b),digest,path);
  return b;
};
assert.equal(process.version,"v24.24.0");
check(process.execPath,"564f3d4289b0ce68b048c6ec3555e7b37154ff4419409c7f1319ab211609d9cd");
for (const [f,h] of Object.entries(profile)) check(join(archive,f),h);
const zip = check(join(archive,"python315-l1.zip"),profile["python315-l1.zip"]);
const manifestBytes = readFileSync(manifestPath);
const manifest = JSON.parse(manifestBytes);
const raw = check(rawPath,manifest.raw_sha256);
const bytes = check(modulePath,manifest.metered_sha256);
assert(raw.length < 8*1024*1024 && bytes.length < 8*1024*1024);
function memoryLimits(binary) {
  assert.equal(binary.subarray(0,8).toString("hex"),"0061736d01000000");
  let p=8;
  const leb = () => {
    let n=0, shift=0;
    for (;;) {
      assert(p<binary.length && shift<=28);
      const x=binary[p++];
      if (shift===28) assert(x<16);
      n+=(x&127)*2**shift;
      if (x<128) return n;
      shift+=7;
    }
  };
  while (p<binary.length) {
    const id=binary[p++], size=leb(), end=p+size;
    assert(end<=binary.length);
    if (id===5) {
      assert.equal(leb(),1);
      assert.equal(leb(),1);  // 32-bit, not shared, explicit maximum.
      const initial=leb(), max=leb();
      assert.equal(p,end);
      assert(initial>0 && initial<=max && max===1536);
      return {initial_pages:initial,max_pages:max};
    }
    p=end;
  }
  throw Error("missing bounded memory");
}
const limits=memoryLimits(bytes);
assert.deepEqual(limits,memoryLimits(raw));
const permitted = new Set(manifest.imports);
const prohibited = /(?:^sock_|thread|spawn|path_unlink|path_rename|path_symlink|fd_pwrite)/;
const module = await WebAssembly.compile(bytes);
const orig = await WebAssembly.compile(raw);
const imports = WebAssembly.Module.imports(module);
assert.deepEqual(imports,WebAssembly.Module.imports(orig));
assert(imports.length && imports.every(({module,name,kind})=>module === "wasi_snapshot_preview1" &&
    kind === "function" && permitted.has(name) && !prohibited.test(name)));
assert.deepEqual(imports.map(x=>x.name),manifest.imports);
assert.deepEqual(WebAssembly.Module.exports(module),[
  ...WebAssembly.Module.exports(orig),{name:"__l1_remaining",kind:"global"}]);
assert(WebAssembly.Module.exports(orig).some(x=>x.name==="_start" && x.kind==="function"));
assert(WebAssembly.Module.exports(orig).every(x=>x.name==="_start" || x.name==="memory"));
const {createWasiRunner} = await import(pathToFileURL(resolve(archive,"shim-candidate/runtime.mjs")));
const run = createWasiRunner(module, new Uint8Array(zip));
const expected = JSON.parse(check(oraclePath,manifest.oracle_sha256));
const predict = check(join(fixtures,"predict.tsv"),expected.query_sha256);
assert.deepEqual(Object.keys(expected.cases),["train-split-x0.tsv","train-split-x1.tsv"]);
const cases = Object.entries(expected.cases).map(([name,o])=>{
  const training = check(join(fixtures,name),o.train_sha256);
  assert(training.length<=8192 && predict.length<=8192);
  return [name,o,training];
});
const evidence = {scope:"archived-local-LX",profile_sha256:sha(JSON.stringify(profile)),
  raw_sha256:sha(raw), module_sha256:sha(bytes), manifest_sha256:sha(manifestBytes),
  module_bytes: bytes.length, limits, imports, fixtures_sha256:cases.map(([_,x])=>x.train_sha256),
  oracle_sha256:manifest.oracle_sha256, fuel_per_case:manifest.fuel_per_case,
};
assert(Number.isInteger(manifest.fuel_per_case) && manifest.fuel_per_case>0 && manifest.fuel_per_case<=25_000_000);
if (mode==="preflight") {
  console.log(JSON.stringify({...evidence,status:"admission-only",guest_started:false},null,2));
} else {
  // Run this branch only after the parent has approved this exact manifest in an available slot.
  mkdirSync(out,{mode:0o700});
  const record = (name,value) => {
    const fd = openSync(join(out,name),"wx");
    try {writeFileSync(fd,JSON.stringify(value,null,2)+"\n");fsyncSync(fd);} finally {closeSync(fd);}
  };
  record("attempt.json",evidence);
  for (const [i,[name,oracle,train]] of cases.entries()) {
    if (String(i) !== which) continue;
    const job={fixture:name,train_sha256:oracle.train_sha256,guest_starts:1};
    record("started-"+i+".json",job);
    const start=performance.now();
    let r;
    try {
      r=run("",{fuel:manifest.fuel_per_case,workspaceFiles:[
        {name:"train.tsv",content:train.toString("ascii")},
        {name:"predict.tsv",content:predict.toString("ascii")}]});
      const elapsed_ms=+(performance.now()-start).toFixed(3);
      assert.equal(r.exit_code,0);
      assert.equal(r.termination,null);
      assert.equal(r.stderr,"");
      assert(r.fuel_used>0 && r.fuel_used<manifest.fuel_per_case);
      const o=JSON.parse(r.stdout);
      assert.equal(o.trees,oracle.trees);
      assert.equal(o.loaded_iterations,oracle.trees);
      assert.deepEqual(o.leaf_indices,oracle.leaf_indices);
      assert.equal(o.scores.length,oracle.scores.length);
      o.scores.forEach((v,j)=>assert(Number.isFinite(v)&&Math.abs(v-oracle.scores[j])<1e-12));
      const tree=o.saved_model || o.tree_text;
      const field=k=>Number(tree.match(new RegExp("^"+k+"=([^\\r\\n]+)$","m"))?.[1]);
      assert.equal(field("num_leaves"),2);
      assert.equal(field("split_feature"),oracle.feature);
      assert(Math.abs(field("split_gain")-oracle.gain)<1e-6);
      assert(Math.abs(field("threshold")-oracle.cut)<1e-12);
      if (o.saved_model) {
        assert.equal(Buffer.byteLength(o.saved_model),o.model_bytes);
        writeFileSync(join(out,"model-"+i+".txt"),o.saved_model,{flag:"wx"});
      }
      const terminal={...job,status:"PASS",elapsed_ms,fuel_used:r.fuel_used,
        scores:o.scores,leaves:o.leaf_indices,split_feature:oracle.feature,gain:field("split_gain"),
        threshold:field("threshold"),stdout_bytes:Buffer.byteLength(r.stdout),
        stdout_sha256:sha(r.stdout),model_bytes:o.model_bytes,
        saved_model_sha256:o.saved_model ? sha(o.saved_model):null,stop_observed:true};
      record("terminal-"+i+".json",terminal);
      console.log(JSON.stringify(terminal,null,2));
    } catch (err) {
      const terminal={...job,status:"FAIL",stop_observed:!!r,
        elapsed_ms:+(performance.now()-start).toFixed(3),error:String(err),
        result:r && {exit_code:r.exit_code,stderr:r.stderr,fuel_used:r.fuel_used,
          termination:r.termination,stdout_bytes:Buffer.byteLength(r.stdout),stdout_sha256:sha(r.stdout)}};
      record("terminal-"+i+".json",terminal);
      console.error(JSON.stringify(terminal,null,2));
      process.exit(1);
    }
  }
}
