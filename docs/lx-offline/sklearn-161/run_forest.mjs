// Dry run by default. Pin source and native inputs; accept only bounded numeric JSON outside the fixtures.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync, writeFileSync, mkdirSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL, fileURLToPath} from 'node:url';
import {gunzipSync} from 'node:zlib';

import {spawnSync} from 'node:child_process';

const args = process.argv.slice(2);
const execute = args.at(-1) === '--run';
if (execute) args.pop();
const model = args.shift();
const explain = model === "tree_shap";
const treeApi = model === "tree_api";
if (!(model === "forest" || explain || treeApi) || args.length !== (explain ? 9 : 8))
  throw Error("usage: node run_forest.mjs forest|tree_api|tree_shap LX_REPO PAIR_A LINK PROJECT SERIAL NEW_RECEIPT JOB FOREST_SRC [FIT_TERMINAL] [--run]");
const [root, runtime, link, projectArg, serialArg, target, jobPath, sourceRoot, fitted] = args.map(p=>resolve(p));
const expectedNative = "22f96086a033bffd3f5acf1121ae61a69fc60377f6f6dbbc0fe3777d9c591a77";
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
const base = readFileSync(projectArg), dependencies = readFileSync(serialArg);
const input = readFileSync(jobPath);
const fit = explain ? readFileSync(fitted) : null;
assert(input.length <= 65536 && (!fit || fit.length <= 16384));
const dir = fileURLToPath(new URL(".", import.meta.url));
for (const [name, digest] of Object.entries({
  "pack_tree_api.py":"6836d48d479dd18925b274787003adac647f45eb7cf40b186913d30eb2d07a5d",
  "verify_tree_api.py":"32c44a67e5da9f7b9890dbe9c2bb4cbfc4ff2156d8e58c0e4de1b6b8dfe10c1e",
  "pack_lx_project.py":"36be9e769c1b7ec9b68d4e7693e98b33efc39399db2ca629b1843c30c3f4bbdd",
  "pack_job.py":"182fd30089fa945d1e6fab8406b2ae8586f3f69385b9f919ac5cea3c71c727d2",
  "pack_forest.py":"a6f23f67308334792416d8b8d71f5f87b5c51920df9eeaec7681053cc5d86263",
  "forest_job.py":"1941ab2ca155def7ed2d1e489e9666566b3fdfd6c2994498f32390416499b5c0",
  "verify_forest.py":"52c28c949315f67618455520dfc3a2155eea5b937c90f903027a050160225c85",
  "forest_explain.py":"307717b39ed75355cde3f70a1b2ffcc9dc6a320e0265b28efec0158ce453ac97",
  "pack_forest_explain.py":"56ba6d66961eecc2d209d04b82f3e7c5698667f6579dad210ce31967ab91a8b1",
  "verify_forest_explain.py":"ebad7a8f091a9b23ad5f9be5b90c4f15df694a828adfd23c3d3d52debf3dc1c7"
})) assert.equal(hash(readFileSync(resolve(dir, name))), digest, name);
const packing = `import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
if len(sys.argv) == 7:
    from pack_forest_explain import package
    extra = [sys.stdin.buffer.read(16385), sys.argv[6]]
else:
    from ${treeApi ? "pack_tree_api" : "pack_forest"} import package
    extra = []
data = Path(sys.argv[5]).read_bytes()
sys.stdout.buffer.write(package(Path(sys.argv[2]), Path(sys.argv[3]), data, Path(sys.argv[4]), *extra))`;
const packArgs = ["-IB", "-c", packing, dir, projectArg, serialArg, sourceRoot, jobPath];
if (explain) packArgs.push(expectedNative);
const packed = spawnSync("python3", packArgs, {input:fit||Buffer.alloc(0)});
assert.equal(packed.status, 0, packed.stderr.toString());
assert.equal(hash(input), hash(readFileSync(jobPath)));
const project = packed.stdout;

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
assert "job.json" in entries and not any(n.endswith("_fixture.py") for n in entries)
deps = _validate(sys.argv[1])
assert not entries & deps
print(len(entries), len(deps))
`;
const preflight = spawnSync("python3", ["-IB", "-c", py, serialArg, job.entry_module], {
  input:project, encoding:"utf8"
});
assert.equal(preflight.status, 0, preflight.stderr);
assert.equal(preflight.stdout, explain ? "6 51\n" : treeApi ? "57 51\n" : "48 51\n");
assert.equal(hash(stdlib), 'b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1');
assert(project.length <= 256 * 1024 && dependencies.length <= 256 * 1024);
assert(Buffer.byteLength(source) <= 16 * 1024);
const fuel = 650_000_000;
const identity = {
  scope:"lx_project_sklearn_161_" + model, entry_module:job.entry_module, hosted:false, fuel_cap:fuel,
  input_sha256:hash(input), project_sha256:hash(project), project_bytes:project.length,
  dependencies_sha256:hash(dependencies), fixed_sha256:hash(source),
  stdlib_sha256:hash(stdlib), loader_sha256:loaderSha, node:process.version,
  runner_sha256:hash(readFileSync(new URL(import.meta.url))),
  ...(explain ? {fitted_receipt_sha256:hash(fit)} : {})
};

function check(stdout) {
  if (Buffer.byteLength(stdout) >= 4000) return false;
  const verify = `import json,sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from verify_forest import LEGACY, verify
from hashlib import sha256
data = Path(sys.argv[2]).read_bytes()
legacy = sha256(data).hexdigest() == LEGACY
raw = sys.stdin.buffer.read()
result = json.loads(raw)
if len(sys.argv) == 5:
    from verify_forest_explain import compare
    from pack_forest_explain import accepted
    job, fit = accepted(data, Path(sys.argv[3]).read_bytes(), sys.argv[4])
    stats = compare(job, fit, result, legacy)
elif result.get("model") == "tree_api" and ${treeApi ? "True" : "False"}:
    from verify_tree_api import decode_and_verify
    stats, _ = decode_and_verify(raw, data)
else:
    if ${treeApi ? "True" : "False"} or result["sklearn"] != "1.6.1": raise ValueError("wrong estimator version")
    stats = verify(json.loads(data), result, legacy)
print(json.dumps(stats))`;
  const argv = ["-IB", "-c", verify, dir, jobPath];
  if (explain) argv.push(fitted, expectedNative);
  const audit = spawnSync("python3", argv, {input:stdout, encoding:"utf8"});
  if (audit.status !== 0) return false;
  return JSON.parse(audit.stdout);
}

if (!execute) {
  console.log(JSON.stringify({...identity,stage:"project_loader_and_archive_checks_only",native_checked:false,guest_count:0}));
} else {
  const receipt = JSON.parse(readFileSync(resolve(link, "link-result.json"),"utf8"));
  const wasm = readFileSync(resolve(link, "metered.wasm"));
  assert.equal(receipt.status,"PASS");
  assert.equal(receipt.stage,"binary_meter");
  assert.equal(receipt.meter_sha256,"77b91ff9abfe2daa7ea0ac46e8cd86d854a5ad70c26e1f0406ff7f351415d59d");
  assert.equal(receipt.reference_sha256,"6f271516cf21d1d66272a33d55459a90ca5d7e9171998e721731bde907c915eb");
  assert.equal(receipt.compact_sha256,"5f2b988e595418567a77dd3e7db6149ec169ab3c8120a948432155e14196f520");
  assert.equal(receipt.wasm_import_signatures_sha256,"aeab0938e1dc9e4afaf61c77d908ce565c389e6b38fa74cb9264ca3fdc8ddbd2");
  assert.equal(receipt.reference_functions,35808);
  assert.equal(receipt.reference_loops,74023);
  assert.equal(receipt.functions,35099);
  assert.equal(receipt.loops,73749);
  assert.equal(receipt.metered_sha256,"22f96086a033bffd3f5acf1121ae61a69fc60377f6f6dbbc0fe3777d9c591a77");
  assert.equal(receipt.scope,"sklearn_161_forest");
  assert.equal(receipt.builder_sha256, "4a6c4f7a70fc8ab2cbf3883bf8d51f1fe6432f4f36e390a8a14f3315b7fd6a3b");
  assert.equal(receipt.shap_kernel,true);
  assert.equal(receipt.hosted,false);
  assert.equal(receipt.guest_count,0);
  assert.equal(receipt.metered_sha256,hash(wasm));
  assert.equal(receipt.metered_sha256,expectedNative);
  assert.deepEqual(receipt.memory,[640,1536]);
  assert.equal(receipt.metered_bytes,wasm.length);
  assert(wasm.length < 32 * 1024 * 1024);
  identity.wasm_sha256 = hash(wasm);
  mkdirSync(target);
  const save = (file,row) => writeFileSync(resolve(target,file),JSON.stringify(row,null,2)+'\n',{flag:'wx'});
  save('started.json', identity);
  const start = performance.now();
  const noPlot = Object.fromEntries([['matplotlibrc', [0, 0]],
    ...Array.from({length: 203}, (_, i) => ['unused'+i, [0, 0]])]);
  const {createWasiRunner} = await import(pathToFileURL(loader).href);
  const run = createWasiRunner(new WebAssembly.Module(wasm), stdlib, new Uint8Array(0), noPlot);
  const result = run(source, {fuel, projectFiles:[
    {name:'project.zip',data:project}, {name:'dependencies.zip',data:dependencies}
  ]});
  const verification = hash(input) === hash(readFileSync(jobPath)) &&
      (!fit || hash(fit) === hash(readFileSync(fitted))) &&
      result.exit_code === 0 && result.termination === null && result.stderr === "" &&
      result.fuel_used > 0 && result.fuel_used <= fuel && check(result.stdout);
  const record = {...identity,status:verification?"COMPLETED":"FAIL",guest_count:1,verification,
    wall_ms_including_compile:Math.round(performance.now()-start),
    stdout_bytes:Buffer.byteLength(result.stdout),stdout_sha256:hash(result.stdout),result};
  save("terminal.json",record);
  console.log(JSON.stringify(record));
  if (!verification) process.exitCode=1;
}
