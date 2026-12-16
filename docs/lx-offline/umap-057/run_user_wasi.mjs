// Dry run by default. Pin source and native inputs; accept only bounded numeric JSON outside the fixtures.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync, writeFileSync, mkdirSync, openSync, closeSync, fstatSync, readSync, constants} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL, fileURLToPath} from 'node:url';
import {gunzipSync} from 'node:zlib';

import {spawnSync} from 'node:child_process';

const args = process.argv.slice(2);
const action = ["--admit", "--run"].includes(args.at(-1)) ? args.pop() : "dry";
if (args.length !== 11)
  throw Error("usage: node run_user_wasi.mjs LX_REPO PAIR_A LINK_RECORD LINK_WORK CLASSICAL_PROJECT SERIAL NEW_RECEIPT JOB HDBSCAN_SOURCE SKLEARN_SOURCE UMAP_SOURCE [--admit|--run]");
const [root, runtime, link, work, projectArg, serialArg, target, jobPath, hdbscan, sklearn, umap] = args.map(p=>resolve(p));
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
function bounded(path, cap) {
  const fd = openSync(path, constants.O_RDONLY | constants.O_NONBLOCK | constants.O_NOFOLLOW);
  try {
    const st = fstatSync(fd);
    assert(st.isFile() && st.size > 0 && st.size <= cap, "wrong file type or size");
    const data = Buffer.alloc(st.size + 1);
    let total = 0;
    while (total < data.length) {
      const n = readSync(fd, data, total, data.length - total, null);
      if (n === 0) break;
      total += n;
    }
    assert.equal(total, st.size, "file changed while reading");
    return data.subarray(0,total);
  } finally { closeSync(fd); }
}
const base = bounded(projectArg, 256*1024), dependencies = bounded(serialArg, 256*1024);
const input = bounded(jobPath, 65536);
assert(input.length <= 65536);
const dir = fileURLToPath(new URL(".", import.meta.url));
for (const [name, digest] of Object.entries({
  "pack_user_wasi.py": "6b056fe5b1b568e0817c2bcd88f0c597d591427822590dadd076cff994785cd8",
  "user_input.py": "0826eb85c208d5b2fb1ac5e6f8632881f30a339e8b88ec779b387cb5e8547c08",
  "user_layout_job.py": "7f82d022315070da878410f071d9f6c5e4d980ec4b73193579260d21103f5e51",
  "verify_user_wasi.py": "c765cc65f01d2348958adf1a3e0b58d4fe812df02b56bd68b857fe1584f3eb0a",
  "trust_check.py": "e38587cc20b98952a82282da503a6687d346edbc99b1d28557e14f2391152fda",
  "../sklearn-161/pack_hdbscan.py": "ca1c97237300b974c32923e2fba3c0a600d50ea8709c24c90f6f45b5a77bdf5b",
  "../sklearn-161/hdbscan_sources.py": "519b08d09216e4f9ee0749e46926491995939a871ed1d48972bf98a8bddd8770",
  "../sklearn-161/hdbscan-pins.json": "6350bbbca081d671b597220d1b457b94d7607b0859cb187439f9889946b6957e",
  "../sklearn-161/pack_scores.py": "2f249946ff1c6f40b4bd6235b07e42ac521ee66cedb71da10c72daa105f47ed2",
  "../sklearn-161/pack_job.py": "182fd30089fa945d1e6fab8406b2ae8586f3f69385b9f919ac5cea3c71c727d2",
  "../sklearn-161/pack_lx_project.py": "36be9e769c1b7ec9b68d4e7693e98b33efc39399db2ca629b1843c30c3f4bbdd",
  "../sklearn-161/scores-pins.json": "db582439ca289c96a09cbf752a4d0438b3f15c3e9bb697b6d5eb30aecd68d983",
  "../sklearn-161/scores_fixture.py": "f408cadbe7ce1dd94a5ddcc8ca1aeae6de4124205cec19a78aec664d427ff4bd",
  "../sklearn-161/hdbscan_job.py": "23bb82f561437cff3aca0f207aeb7e603df14f707b614f806b4313143183f492"
}))
  assert.equal(hash(readFileSync(resolve(dir, name))), digest, name);
assert(input.length > 0 && input.length <= 65536);
const packed = spawnSync("python3", ["-IB", resolve(dir,"pack_user_wasi.py"), projectArg, serialArg, hdbscan, sklearn, umap, "-"], {input});
assert.equal(packed.status, 0, packed.stderr.toString());
assert.equal(hash(input), hash(bounded(jobPath,65536)));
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
assert.equal(preflight.stdout, "51 51\n");
assert.equal(hash(stdlib), 'b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1');
assert(project.length <= 256 * 1024 && dependencies.length <= 256 * 1024);
assert(Buffer.byteLength(source) <= 16 * 1024);
const fuel = 650_000_000;
const identity = {
  scope:"lx_project_umap057_hdbscan040_user", entry_module:job.entry_module, hosted:false, fuel_cap:fuel,
  input_sha256:hash(input), project_sha256:hash(project), project_bytes:project.length,
  dependencies_sha256:hash(dependencies), fixed_sha256:hash(source),
  stdlib_sha256:hash(stdlib), loader_sha256:loaderSha, node:process.version,
  runner_sha256:hash(readFileSync(new URL(import.meta.url)))
};

function check(stdout) {
  if (Buffer.byteLength(stdout) >= 4000) return false;
  const args = ["-IB",resolve(dir,"verify_user_wasi.py"), "--input-b64", input.toString("base64")];
  if (hash(input) === "5949219b8d0a23c87b8aa36d2cc0269944ef122889b6625c27fb605bbb191d56") args.push("--example");
  const audit = spawnSync("python3", args, {input:stdout, encoding:"utf8"});
  if (audit.status !== 0) return false;
  return JSON.parse(audit.stdout);
}

if (action === "dry") {
  console.log(JSON.stringify({...identity,stage:"project_loader_and_archive_checks_only",native_checked:false,guest_count:0}));
} else {
  const receipt = JSON.parse(readFileSync(resolve(link, "link-result.json"),"utf8"));
  const wasm = readFileSync(resolve(work, "composed/metered.wasm"));
  assert.equal(receipt.status,"PASS");
  assert.deepEqual(receipt.modules,["sklearn.__check_build._check_build","sklearn.utils._isfinite","sklearn.utils.sparsefuncs_fast","sklearn.utils.murmurhash","sklearn.utils._openmp_helpers","hdbscan._hdbscan_tree","hdbscan._hdbscan_linkage","hdbscan._hdbscan_reachability","_umap_epoch"]);
  assert.match(receipt.compact_sha256,/^[0-9a-f]{64}$/);
  assert.equal(receipt.reader_sha256,"0c8421b6f17eeab30cf9a7ade4e62d1678167da72463741a49043665a23c6886");
  assert.equal(receipt.scope,"umap057_hdbscan040_fresh");
  assert.equal(receipt.hosted,false);
  assert.equal(receipt.guest_count,0);
  assert.equal(receipt.builder_sha256,"9876fc63eb2b5bcf3fab1fd4b7aadfd57bd7f7fc437609532401cb2ba2dcca0c");
  assert.equal(receipt.source_manifest_sha256,"6350bbbca081d671b597220d1b457b94d7607b0859cb187439f9889946b6957e");
  assert.equal(receipt.reference_sha256,"6f271516cf21d1d66272a33d55459a90ca5d7e9171998e721731bde907c915eb");
  assert.equal(receipt.wasm_import_signatures_sha256,"aeab0938e1dc9e4afaf61c77d908ce565c389e6b38fa74cb9264ca3fdc8ddbd2");
  assert.equal(receipt.meter_sha256,"77b91ff9abfe2daa7ea0ac46e8cd86d854a5ad70c26e1f0406ff7f351415d59d");
  assert.equal(receipt.previous_reference_only,true);
  assert.equal(Object.keys(receipt.fresh_helper_objects).length,6);
  assert(Number.isInteger(receipt.functions) && receipt.functions > 30000 && receipt.functions <= 40000);
  assert(Number.isInteger(receipt.loops) && receipt.loops > 500);
  assert.equal(receipt.kernels._umap_epoch,"64343a2dfd20c64f6e15d516b6700e0a1a6f2cb93610dce42f4f23cfbf067548");
  assert.equal(receipt.metered_sha256,hash(wasm));
  assert.equal(receipt.metered_sha256,"5d2b525eb6ec60ec7263447df6faa4b29b3d5e954d9b11d55a59bb0bfffa4122");
  assert.equal(identity.project_sha256,process.env.LX_UMAP_PROJECT_SHA);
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
    const prior = JSON.parse(readFileSync(process.env.LX_UMAP_ADMISSION,"utf8"));
    assert(prior.admitted && prior.guest_count === 0);
    for (const [name, value] of Object.entries(identity)) assert.equal(prior[name], value, name);
    mkdirSync(target);
    const save = (file,row) => writeFileSync(resolve(target,file),JSON.stringify(row,null,2)+'\n',{flag:'wx'});
    save('started.json', identity);
    const start = performance.now();
    const result = run(source, {fuel, projectFiles:[
      {name:'project.zip',data:project}, {name:'dependencies.zip',data:dependencies}
    ]});
    const elapsed = Math.round(performance.now() - start);
    const verification = hash(input) === hash(bounded(jobPath,65536)) &&
        result.exit_code === 0 && result.termination === null && result.stderr === "" &&
        result.fuel_used > 0 && result.fuel_used <= fuel && check(result.stdout);
    const record = {...identity,status:verification?"COMPLETED":"FAIL",guest_count:1,verification,
      guest_wall_ms:elapsed,stdout_bytes:Buffer.byteLength(result.stdout),stdout_sha256:hash(result.stdout),result};
    save("terminal.json",record);
    console.log(JSON.stringify(record));
    if (!verification) process.exitCode=1;
  }
}
