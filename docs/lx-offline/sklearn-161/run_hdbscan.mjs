// Dry run by default. Pin source and native inputs; accept only bounded numeric JSON outside the fixtures.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync, writeFileSync, mkdirSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL, fileURLToPath} from 'node:url';
import {gunzipSync} from 'node:zlib';

import {spawnSync} from 'node:child_process';

const args = process.argv.slice(2);
const action = ["--admit", "--run"].includes(args.at(-1)) ? args.pop() : "dry";
if (args.length !== 10)
  throw Error("usage: node run_hdbscan.mjs LX_REPO PAIR_A LINK_RECORD LINK_WORK CLASSICAL_PROJECT SERIAL NEW_RECEIPT JOB HDBSCAN_SOURCE SKLEARN_SOURCE [--admit|--run]");
const [root, runtime, link, work, projectArg, serialArg, target, jobPath, hdbscan, sklearn] = args.map(p=>resolve(p));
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
assert(input.length <= 65536);
const dir = fileURLToPath(new URL(".", import.meta.url));
for (const [name, digest] of Object.entries({
  "pack_lx_project.py": "36be9e769c1b7ec9b68d4e7693e98b33efc39399db2ca629b1843c30c3f4bbdd",
  "pack_job.py": "182fd30089fa945d1e6fab8406b2ae8586f3f69385b9f919ac5cea3c71c727d2",
  "pack_scores.py": "2f249946ff1c6f40b4bd6235b07e42ac521ee66cedb71da10c72daa105f47ed2",
  "scores-pins.json": "db582439ca289c96a09cbf752a4d0438b3f15c3e9bb697b6d5eb30aecd68d983",
  "scores_fixture.py": "f408cadbe7ce1dd94a5ddcc8ca1aeae6de4124205cec19a78aec664d427ff4bd",
  "hdbscan_sources.py": "519b08d09216e4f9ee0749e46926491995939a871ed1d48972bf98a8bddd8770",
  "hdbscan-pins.json": "6350bbbca081d671b597220d1b457b94d7607b0859cb187439f9889946b6957e",
  "hdbscan_job.py": "23bb82f561437cff3aca0f207aeb7e603df14f707b614f806b4313143183f492",
  "pack_hdbscan.py": "ca1c97237300b974c32923e2fba3c0a600d50ea8709c24c90f6f45b5a77bdf5b",
  "verify_hdbscan.py": "a40104ffd60bb808c04348ffac946a1766831a53b981b71d03da0f236c63eded"
}))
  assert.equal(hash(readFileSync(resolve(dir, name))), digest, name);
const packing = `import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from pack_hdbscan import package
project, deps, data, density, sklearn = [Path(p) for p in sys.argv[2:]]
sys.stdout.buffer.write(package(project, deps, data.read_bytes(), density, sklearn))`;
const packArgs = ["-IB", "-c", packing, dir, projectArg, serialArg, jobPath, hdbscan, sklearn];
const packed = spawnSync("python3", packArgs);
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
assert.equal(preflight.stdout, "47 51\n");
assert.equal(hash(stdlib), 'b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1');
assert(project.length <= 256 * 1024 && dependencies.length <= 256 * 1024);
assert(Buffer.byteLength(source) <= 16 * 1024);
const fuel = 650_000_000;
const identity = {
  scope:"lx_project_hdbscan_040", entry_module:job.entry_module, hosted:false, fuel_cap:fuel,
  input_sha256:hash(input), project_sha256:hash(project), project_bytes:project.length,
  dependencies_sha256:hash(dependencies), fixed_sha256:hash(source),
  stdlib_sha256:hash(stdlib), loader_sha256:loaderSha, node:process.version,
  runner_sha256:hash(readFileSync(new URL(import.meta.url)))
};

function check(stdout) {
  if (Buffer.byteLength(stdout) >= 4000) return false;
  const verify = `import json,sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from verify_hdbscan import verify
print(json.dumps(verify(Path(sys.argv[2]).read_bytes(), sys.stdin.buffer.read()), allow_nan=False))`;
  const audit = spawnSync("python3", ["-IB", "-c", verify, dir, jobPath], {input:stdout, encoding:"utf8"});
  if (audit.status !== 0) return false;
  return JSON.parse(audit.stdout);
}

if (action === "dry") {
  console.log(JSON.stringify({...identity,stage:"project_loader_and_archive_checks_only",native_checked:false,guest_count:0}));
} else {
  const receipt = JSON.parse(readFileSync(resolve(link, "link-result.json"),"utf8"));
  const wasm = readFileSync(resolve(work, "metered.wasm"));
  assert.equal(receipt.status,"PASS");
  assert.deepEqual(receipt.modules,["sklearn.__check_build._check_build","sklearn.utils._isfinite","sklearn.utils.sparsefuncs_fast","sklearn.utils.murmurhash","sklearn.utils._openmp_helpers","hdbscan._hdbscan_tree","hdbscan._hdbscan_linkage","hdbscan._hdbscan_reachability"]);
  assert.equal(receipt.compact_sha256,"f1626b903ab2e1543ce0c813fca411c8a67ad095f5c63129843b972cc8196865");
  assert.equal(receipt.reader_sha256,"0c8421b6f17eeab30cf9a7ade4e62d1678167da72463741a49043665a23c6886");
  assert.equal(receipt.scope,"hdbscan_040");
  assert.equal(receipt.hosted,false);
  assert.equal(receipt.guest_count,0);
  assert.equal(receipt.builder_sha256,"8f8dde0191dbb7eeda7caaa421385729995a451e9335b7fb3fb361921df23471");
  assert.equal(receipt.source_manifest_sha256,"6350bbbca081d671b597220d1b457b94d7607b0859cb187439f9889946b6957e");
  assert.equal(receipt.reference_sha256,"6f271516cf21d1d66272a33d55459a90ca5d7e9171998e721731bde907c915eb");
  assert.equal(receipt.wasm_import_signatures_sha256,"aeab0938e1dc9e4afaf61c77d908ce565c389e6b38fa74cb9264ca3fdc8ddbd2");
  assert.equal(receipt.meter_sha256,"77b91ff9abfe2daa7ea0ac46e8cd86d854a5ad70c26e1f0406ff7f351415d59d");
  assert.equal(receipt.reference_loops,74023);
  assert.equal(receipt.functions,35041);
  assert.equal(receipt.loops,73611);
  assert.equal(receipt.metered_sha256,"41ee019e910298dddaa79378887eaf371a37fc656f6a8e1880799e5f3e532aa0");
  assert.equal(receipt.metered_sha256,hash(wasm));
  assert.equal(receipt.metered_bytes,wasm.length);
  assert(wasm.length < 32 * 1024 * 1024);
  assert.deepEqual(receipt.memory,[640,1536]);
  assert(WebAssembly.validate(wasm));
  identity.wasm_sha256 = hash(wasm);
  const noPlot = Object.fromEntries([['matplotlibrc', [0, 0]],
    ...Array.from({length: 203}, (_, i) => ['unused'+i, [0, 0]])]);
  const {createWasiRunner} = await import(pathToFileURL(loader).href);
  const module = new WebAssembly.Module(wasm);
  const imports = WebAssembly.Module.imports(module);
  assert.equal(imports.length, 42);
  assert(imports.every(x=>x.module==="wasi_snapshot_preview1"));
  assert.deepEqual(WebAssembly.Module.exports(module).map(x=>x.name),["memory","_start","__l1_remaining"]);
  const run = createWasiRunner(module, stdlib, new Uint8Array(0), noPlot);
  assert.equal(typeof run,"function");
  if (action === "--admit") {
    console.log(JSON.stringify({...identity,stage:"strict_admission_only",native_checked:true,
      guest_count:0,admitted:true,imports:imports.length,memory_pages:receipt.memory,wasm_bytes:wasm.length}));
  } else {
    mkdirSync(target);
    const save = (file,row) => writeFileSync(resolve(target,file),JSON.stringify(row,null,2)+'\n',{flag:'wx'});
    save('started.json', identity);
    const start = performance.now();
    const result = run(source, {fuel, projectFiles:[
      {name:'project.zip',data:project}, {name:'dependencies.zip',data:dependencies}
    ]});
    const elapsed = Math.round(performance.now() - start);
    const verification = hash(input) === hash(readFileSync(jobPath)) &&
        result.exit_code === 0 && result.termination === null && result.stderr === "" &&
        result.fuel_used > 0 && result.fuel_used <= fuel && check(result.stdout);
    const record = {...identity,status:verification?"COMPLETED":"FAIL",guest_count:1,verification,
      guest_wall_ms:elapsed,stdout_bytes:Buffer.byteLength(result.stdout),stdout_sha256:hash(result.stdout),result};
    save("terminal.json",record);
    console.log(JSON.stringify(record));
    if (!verification) process.exitCode=1;
  }
}
