// Dry run by default. Pin source and native inputs; accept only bounded numeric JSON outside the fixtures.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync, writeFileSync, mkdirSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL, fileURLToPath} from 'node:url';
import {gunzipSync} from 'node:zlib';

import {spawnSync} from 'node:child_process';

const args = process.argv.slice(2);
if (args.length !== 8)
  throw Error("usage: node admit_tree.mjs LX_REPO RUNTIME METER_DIR PROJECT BASE_PROJECT SERIAL FIXTURE CONTROL_WASM");
const [root,runtime,link,projectArg,baseArg,serialArg,jobPath,control]=args.map(p=>resolve(p));
const hash = x => createHash('sha256').update(x).digest('hex');
const loader = resolve(runtime, 'site-wasi-runtime.mjs');
const loaderSha = hash(readFileSync(loader));
assert.equal(loaderSha, 'a457750026b2f1e8cad2ab8f707895e7ea2d267415ec9066a1b9dea940a1bb83');
const shim = {
  'shim/dist/debug.js': 'a91848ee180529e2a60c05dfb9584cad19cd4e1c6f391fdb76a938bcae4c0328',
  'shim/dist/fd.js': '9e82e1fc1bfd3e3573f64349dc42b4b624ed61d24e5c553f2bb4d041444f166c',
  'shim/dist/fs_mem.js': '85dbc9e0ee784d9ff8b55452644e00bf7058e32355aab974f8b71d7d85772324',
  'shim/dist/fs_opfs.js': '4b96aaeb5ac5986cf802cbf22b975c656682d22a38248160c96fc2ded5644869',
  'shim/dist/index.js': '7e2fd52ee3f728bb0b1d6e449724e0f13e3d586bb25bde6e02a66366175b5605',
  'shim/dist/strace.js': 'ece435d3784d928d02bff4d015b7cb686f8c06de8536ff9f8ebc38a8f403a3be',
  'shim/dist/wasi.js': '168eb977a826f75ab0c39f9322f78cc58dbd5b233019ad1d6a7e940af8a7c4aa',
  'shim/dist/wasi_defs.js': '0db0f42ba330749a7b05095ea1fd0ff63fd2b30e84cead30fe4c28359d15f194',
  'shim/package.json': '4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c',
};
for (const [name, want] of Object.entries(shim))
  assert.equal(hash(readFileSync(resolve(runtime, name))), want, name);
const base=readFileSync(baseArg), dependencies=readFileSync(serialArg), input=readFileSync(jobPath);
const project=readFileSync(projectArg);
assert.equal(hash(project),"3bcf083986883143b142d13ca3cca56aa12fbf11a4cc9f185c0490999aa0ebac");
assert.equal(hash(input),"5cf8540e2c39064e1b053b9ab6afdb664f9e28be0ac43164c31e21925475ade3");
const stdlib = gunzipSync(readFileSync(resolve(runtime, 'research-integrated.zip.gz')),
                          {maxOutputLength:64*1024*1024});
const file = name => resolve(root, name);
assert.equal(hash(readFileSync(file("project-bundle.mjs"))), "27c9bfbfe22248f5bac368a853e7924ed98b7d816acc68bb7e3100df19dfa51e");
assert.equal(hash(readFileSync(file("transfer-session.mjs"))), "df5f8296dd6cfb1d898a0faddc00413497af0c0db1ae4b48c09c79cca2714e1e");
const {l1ProjectEntry, l1LoadBundle, l1ProjectProgram} = await import(pathToFileURL(file("project-bundle.mjs")));
const key = "research-runner/v1/datasets/";
const data = [project,dependencies];
const ids = data.map(hash);
assert.deepEqual([hash(base),ids[1]],[
  "09cd8e03b66d7dfb5995051e4ff8024f79383311efb7e5ff108912a3a2017f8d",
  "99803bfd5f642efb2cf9c1ae5aca4925bb4343d18726683842c14adc8ff34cb0"
]);
const store = {async get(path) {
  const bytes = data[ids.findIndex(id=>path === key+id)];
  if (!bytes) return null;
  return {size:bytes.length, body:new Blob([bytes]).stream()};
}};
for (const [i,id] of ids.entries()) assert.deepEqual(Buffer.from(await l1LoadBundle(store, id)), data[i]);
const job = {entry_module:"lx_model",project_id:ids[0],dependency_id:ids[1],argv:[]};
assert(l1ProjectEntry.test(job.entry_module));
const source = l1ProjectProgram(job);
assert.equal(hash(source),"0cb03048d8ce4993c9b199e3dc2a7ce7713e8687c1040bc99e1e7845db2fcb32");
const validator = source.split("name = " + JSON.stringify(job.entry_module))[0];
assert(validator.endsWith("    return used\n"));
const py = validator + `
import io
entries = _validate(io.BytesIO(sys.stdin.buffer.read()))
assert sys.argv[2] + ".py" in entries
assert "sklearn/tree/_classes.py" in entries and "tree_eval.py" in entries and "job.json" in entries and not any(n.endswith("_fixture.py") for n in entries)
deps = _validate(sys.argv[1])
assert not entries & deps
print(len(entries), len(deps))
`;
const preflight = spawnSync("python3", ["-IB", "-c", py, serialArg, job.entry_module], {
  input:project, encoding:"utf8"
});
assert.equal(preflight.status, 0, preflight.stderr);
assert.match(preflight.stdout,/^(?:[34][0-9]|5[0-9]) 51\n$/);
assert.equal(hash(stdlib), 'b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1');
assert(project.length <= 256 * 1024 && dependencies.length <= 256 * 1024);
assert(Buffer.byteLength(source) <= 16 * 1024);
const fuel = 650_000_000;
const identity = {
  scope:"lx_project_sklearn161_weighted_tree", entry_module:job.entry_module, hosted:false, fuel_cap:fuel,
  input_sha256:hash(input), project_sha256:hash(project), project_bytes:project.length,
  dependencies_sha256:hash(dependencies), fixed_sha256:hash(source),
  stdlib_sha256:hash(stdlib), loader_sha256:loaderSha, node:process.version,
  runner_sha256:hash(readFileSync(new URL("./admit_tree.mjs",import.meta.url)))
};

const receipt=JSON.parse(readFileSync(resolve(link,"link-result.json")));
const wasm=readFileSync(resolve(link,"metered.wasm"));
assert.equal(receipt.status,"PASS");
assert.equal(receipt.stage,"binary_meter");
assert.equal(receipt.shap_kernel,false);
assert.equal(receipt.guest_count,0);
assert.equal(receipt.reused_reader,true);
assert.equal(receipt.compact_sha256,"3efe69a0e92caf8c1ee2f1bdfa77780227bae7b405e8dc6de878573740211140");
assert.equal(receipt.reference_sha256,"5d2b525eb6ec60ec7263447df6faa4b29b3d5e954d9b11d55a59bb0bfffa4122");
assert.equal(receipt.reader_sha256,"0c8421b6f17eeab30cf9a7ade4e62d1678167da72463741a49043665a23c6886");
assert.equal(receipt.meter_sha256,"77b91ff9abfe2daa7ea0ac46e8cd86d854a5ad70c26e1f0406ff7f351415d59d");
assert.equal(receipt.wasm_import_signatures_sha256,"aeab0938e1dc9e4afaf61c77d908ce565c389e6b38fa74cb9264ca3fdc8ddbd2");
assert.equal(receipt.reference_functions,35073);
assert.equal(receipt.reference_loops,73634);
assert.equal(receipt.functions,34978);
assert(Number.isSafeInteger(receipt.loops)&&receipt.loops>70000&&receipt.loops<80000);
assert.equal(hash(wasm),receipt.metered_sha256);
assert.equal(hash(wasm),process.env.LX_TREE_METERED_SHA);
assert.equal(wasm.length,receipt.metered_bytes);
assert(wasm.length < 32 * 1024 * 1024);
assert.deepEqual(receipt.memory,[640,1536]);
assert(WebAssembly.validate(wasm));
const ref=readFileSync(control);
assert.equal(hash(ref),receipt.reference_sha256);
const a=new WebAssembly.Module(wasm), b=new WebAssembly.Module(ref);
assert.deepEqual(WebAssembly.Module.imports(a),WebAssembly.Module.imports(b));
assert.equal(WebAssembly.Module.imports(a).length,42);
assert(WebAssembly.Module.imports(a).every(z=>z.module==="wasi_snapshot_preview1"&&z.kind==="function"));
assert.deepEqual(WebAssembly.Module.exports(a),[
  {name:"memory",kind:"memory"},{name:"_start",kind:"function"},{name:"__l1_remaining",kind:"global"}
]);
for (const name of ["_utils","_criterion","_partitioner","_splitter","_tree"])
  assert(wasm.includes(Buffer.from("sklearn.tree."+name)));
assert(!wasm.includes(Buffer.from("shap._cext")));
const noPlot=Object.fromEntries([["matplotlibrc",[0,0]],
  ...Array.from({length:203},(_,i)=>["unused"+i,[0,0]])]);
const {createWasiRunner}=await import(pathToFileURL(loader).href);
assert.equal(typeof createWasiRunner(a,stdlib,new Uint8Array(0),noPlot),"function");

const admission={...identity,stage:"strict_admission_only",native_checked:true,guest_count:0,admitted:true,
  wasm_sha256:hash(wasm),wasm_bytes:wasm.length,memory_pages:receipt.memory,imports:42,
  imports_signature_sha256:receipt.wasm_import_signatures_sha256,guarded_functions:receipt.functions,guarded_loops:receipt.loops};
const observed=readFileSync(process.env.LX_TREE_ADMISSION);
assert.equal(hash(observed),"4f332b87d517727f0375bb888b8a32ed091beb4676a95ff6ef3c1bc513068f5a");
assert.deepEqual(admission,JSON.parse(observed));
assert.equal(admission.runner_sha256,"4dd00fce19920377267967ba535e7ec4238a4af52ecdcfdd12b546b3c3db8fbe");
const output=resolve(process.env.LX_TREE_RECEIPTS);
const oracle=resolve(fileURLToPath(new URL(".", import.meta.url)),"oracle.py");
assert.equal(hash(readFileSync(oracle)),"15c09707458f3fd1d00176c1f3d8a3ebf27eab62e0b8f27e7250b970163652a0");
const run=createWasiRunner(a,stdlib,new Uint8Array(0),noPlot);
mkdirSync(output);
const save=(n,o)=>writeFileSync(resolve(output,n),JSON.stringify(o,null,2)+"\n",{flag:"wx"});
const start={...admission,stage:"guest_start",admitted:true,guest_count:0,execution_runner_sha256:hash(readFileSync(new URL(import.meta.url)))};
save("started.json",start);
const t=performance.now();
const result=run(source,{fuel,projectFiles:[{name:"project.zip",data:project},{name:"dependencies.zip",data:dependencies}]});
const elapsed=Math.round(performance.now()-t);
let verification=false;
if(result.exit_code===0 && result.termination===null && result.stderr==="" && result.fuel_used>0 &&
   result.fuel_used<=fuel && Buffer.byteLength(result.stdout)<4000){
  const check=spawnSync("python3",["-IB",oracle],{input:result.stdout,encoding:"utf8"});
  if(check.status===0) verification=JSON.parse(check.stdout);
}
const terminal={...start,stage:"guest_terminal",scope:"lx_project_sklearn161_weighted_tree",guest_count:1,
  status:verification?"COMPLETED":"FAIL",verification,guest_wall_ms:elapsed,stdout_bytes:Buffer.byteLength(result.stdout),
  stdout_sha256:hash(result.stdout),result};
save("terminal.json",terminal);
console.log(JSON.stringify(terminal));
if(!verification) process.exitCode=1;
