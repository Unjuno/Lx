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
const linear = model === "linear";
const userJob = linear || model === "data";
if (!["gaussian", "kmeans", "scores", "data", "linear"].includes(model) ||
    args.length !== (linear ? 8 : userJob ? 7 : 6))
  throw Error('usage: node run_classical.mjs gaussian|kmeans|scores|data|linear LX_REPO PAIR_A LINK_DIR PROJECT_ZIP SERIAL_ZIP NEW_RECEIPT [INPUT.json [SKLEARN_SOURCE]] [--run]');
const [root, runtime, link, projectArg, serialArg, target, jobPath, sourceRoot] = args.map(p => resolve(p));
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
const input = userJob ? readFileSync(jobPath) : null;
const project = userJob ? pack(input) : base;

function pack(raw) {
  assert(raw.length <= 65536);
  const dir = fileURLToPath(new URL(".", import.meta.url));
  for (const [file, sha] of Object.entries({
    ...(linear ? {
      "pack_linear.py": "60df80fb7cb2b6f3ffbcaf5cf62f4a11bd2b8a40bd8fdc5aab7023271e8b9ea3",
      "linear_job.py": "e9c46bcd73fcfdc00c06c4008572f190627198ea65b499eb8a736fca8c557907"
    } : {}),
    "pack_job.py": "182fd30089fa945d1e6fab8406b2ae8586f3f69385b9f919ac5cea3c71c727d2",
    "pack_lx_project.py": "36be9e769c1b7ec9b68d4e7693e98b33efc39399db2ca629b1843c30c3f4bbdd",
    "lx_model.py": "8609e6f97e39068a9b28f6e7a44b21bbf8af0f9787c7db08901b0c5d4a8a4361"
  })) assert.equal(hash(readFileSync(resolve(dir, file))), sha, file);
  const py = `import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
if len(sys.argv) == 5:
    from pack_linear import package
else:
    from pack_job import package
extra = [Path(sys.argv[4])] if len(sys.argv) == 5 else []
sys.stdout.buffer.write(package(Path(sys.argv[2]), Path(sys.argv[3]), sys.stdin.buffer.read(65537), *extra))`;
  const argv = ["-IB", "-c", py, dir, projectArg, serialArg];
  if (linear) argv.push(sourceRoot);
  const step = spawnSync("python3", argv, {input:raw});
  assert.equal(step.status, 0, step.stderr.toString());
  return step.stdout;
}

const stdlib = gunzipSync(readFileSync(resolve(runtime, 'research-integrated.zip.gz')),
                          {maxOutputLength:64*1024*1024});
const file = name => resolve(root, name);
assert.equal(hash(readFileSync(file("project-bundle.mjs"))), "27c9bfbfe22248f5bac368a853e7924ed98b7d816acc68bb7e3100df19dfa51e");
assert.equal(hash(readFileSync(file("transfer-session.mjs"))), "df5f8296dd6cfb1d898a0faddc00413497af0c0db1ae4b48c09c79cca2714e1e");
const {l1ProjectEntry, l1LoadBundle, l1ProjectProgram} = await import(pathToFileURL(file("project-bundle.mjs")));
const key = "research-runner/v1/datasets/";
const data = [project,dependencies];
const ids = data.map(hash);
const scoring = model === "scores";
assert.deepEqual([hash(base), ids[1]], [
  scoring ? "f80dc1f853e336719d28bb0964fddd6b4e1ef1b79548a80592e03a657cfd96e0"
          : "09cd8e03b66d7dfb5995051e4ff8024f79383311efb7e5ff108912a3a2017f8d",
  "99803bfd5f642efb2cf9c1ae5aca4925bb4343d18726683842c14adc8ff34cb0"
]);
const store = {async get(path) {
  const bytes = data[ids.findIndex(id=>path === key+id)];
  if (!bytes) return null;
  return {size:bytes.length, body:new Blob([bytes]).stream()};
}};
for (const [i,id] of ids.entries()) assert.deepEqual(Buffer.from(await l1LoadBundle(store, id)), data[i]);
const job = {entry_module:userJob ? "lx_model" : model + "_fixture", project_id:ids[0],dependency_id:ids[1],argv:[]};
assert(l1ProjectEntry.test(job.entry_module));
const source = l1ProjectProgram(job);
assert.equal(hash(source), userJob ? "0cb03048d8ce4993c9b199e3dc2a7ce7713e8687c1040bc99e1e7845db2fcb32"
    : scoring ? "469fb14f5b7184a841a48906f4d25798eb2cea6c8115c0155eaffaf09e9cfece"
    : model === "gaussian"
    ? "81b69e1632c7e49f0f165b3d5f1403902d668c1f8317b37305db2b3020632a46"
    : "841f506fb8df0a0f817da3ecb588aa6b0a83cdbaab190dfea34ffd8c64327479");
const validator = source.split("name = " + JSON.stringify(job.entry_module))[0];
assert(validator.endsWith("    return used\n"));
const py = validator + `
import io
entries = _validate(io.BytesIO(sys.stdin.buffer.read()))
assert sys.argv[2] + ".py" in entries
if sys.argv[2] == "lx_model":
    assert "job.json" in entries and not any(n.endswith("_fixture.py") for n in entries)
else:
    assert "gaussian_fixture.py" in entries and "kmeans_fixture.py" in entries
deps = _validate(sys.argv[1])
assert not entries & deps
print(len(entries), len(deps))
`;
const preflight = spawnSync("python3", ["-IB", "-c", py, serialArg, job.entry_module], {
  input:project, encoding:"utf8"
});
assert.equal(preflight.status, 0, preflight.stderr);
assert.equal(preflight.stdout, linear ? "47 51\n" : scoring ? "48 51\n" : "45 51\n");

assert.equal(hash(stdlib), 'b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1');
assert(project.length <= 256 * 1024 && dependencies.length <= 256 * 1024);
assert(Buffer.byteLength(source) <= 16 * 1024);
const expected = userJob ? null : scoring
       ? "96x2 SSE 8.11395299 ARI 1 perturbed 0.81803918\n96x6 SSE 16.51159686 ARI 1 perturbed 0.81803918\n"
       : model === "kmeans" ? "KMeans 1.6.1 legacy 1.0 [0, 0, 0, 1, 1, 1, 0, 1, 0, 1]\nweighted 20.750000 [0, 1, 2, 0, 0, 0, 0, 1]\n"
       : "GaussianNB 1.6.1 [6.0, 7.0] [-2, 7, -2, 7, -2, 7, 7, -2]\np7 0.00018373 0.99795063 0.34759669 0.88807574 0.26717742 0.74094518 0.95688940 0.31654954\n";
const fuel = 650_000_000;
const identity = {
  scope: 'lx_project_sklearn_161_' + model, entry_module:job.entry_module, hosted: false, fuel_cap: fuel,
  project_sha256: hash(project), dependencies_sha256: hash(dependencies),
  fixed_sha256: hash(source), expected_stdout_sha256: userJob ? null : hash(expected),
  stdlib_sha256: hash(stdlib), loader_sha256: loaderSha,
  runner_sha256:hash(readFileSync(new URL(import.meta.url))), node:process.version
};
if (userJob) {
  identity.input_sha256 = hash(input);
  identity.output_check = "shape_and_consistency_only";
}

function linearConsistency(x, y) {
  const p = x.train[0].length, outputs = x.targets[0].length;
  const vector = (v,n) => Array.isArray(v) && v.length === n && v.every(Number.isFinite);
  if (y.format !== x.format || !vector(y.intercepts, outputs) || !vector(y.weighted_sse, outputs) ||
      y.coefficients.length !== outputs || !y.coefficients.every(row => vector(row, p)) ||
      !y.predictions.every(row => vector(row, outputs))) return false;
  if (x.format === "dense" && (!Number.isInteger(y.rank) || y.rank < 0 ||
      y.rank > Math.min(x.train.length, p) || !vector(y.singular_values, Math.min(x.train.length, p))))
    return false;
  for (let j = 0; j < outputs; j++) {
    const pred = row => row.reduce((s,v,i) => s + y.coefficients[j][i]*v, y.intercepts[j]);
    for (const [i, row] of x.queries.entries()) {
      const estimate = pred(row);
      if (!Number.isFinite(estimate) ||
          Math.abs(estimate - y.predictions[i][j]) > 1e-8*Math.max(1, Math.abs(estimate))) return false;
    }
    const loss = x.train.reduce((s,row,i) =>
      s + (x.weights?.[i] ?? 1)*(pred(row) - x.targets[i][j])**2, 0);
    if (!Number.isFinite(loss) || y.weighted_sse[j] < 0 ||
        Math.abs(loss - y.weighted_sse[j]) > 1e-8*Math.max(1, loss)) return false;
  }
  return true;
}

function consistent(stdout) {
  try {
    const x = JSON.parse(input.toString("utf8")), y = JSON.parse(stdout);
    if (y.model !== x.model || !Array.isArray(y.predictions) || y.predictions.length !== x.queries.length)
      return false;
    if (linear) return linearConsistency(x, y);
    if (x.model === "gaussian") {
      const labels = [...new Set(x.labels)].sort((a,b) => a - b);
      assert.deepEqual(y.classes, labels);
      return y.probabilities.length === x.queries.length && y.probabilities.every((row, i) =>
        row.length === labels.length && row.every(p => Number.isFinite(p) && p >= 0 && p <= 1 + 1e-12) &&
        Math.abs(row.reduce((s,p) => s+p,0) - 1) < 1e-10 &&
        labels[row.indexOf(Math.max(...row))] === y.predictions[i]);
    }
    if (!Number.isFinite(y.inertia) || y.inertia < 0 || y.centers.length !== x.centers.length ||
        !y.centers.every(c => c.length === x.train[0].length && c.every(Number.isFinite))) return false;
    const ds = q => y.centers.map(c => c.reduce((s,v,j) => s + (q[j]-v)**2, 0));
    const loss = x.train.reduce((s,q,i) => s + (x.weights?.[i] ?? 1)*Math.min(...ds(q)), 0);
    return Math.abs(y.inertia - loss) <= 1e-9 * Math.max(1, loss) &&
      x.queries.every((q,i) => {
        const d = ds(q), k = y.predictions[i], best = Math.min(...d);
        return Number.isInteger(k) && d[k] <= best + 1e-10 * Math.max(1, best);
      });
  } catch { return false; }
}
if (!execute) {
  console.log(JSON.stringify({...identity, stage:"project_loader_and_archive_checks_only", native_checked:false, guest_count:0}));
} else {
  const receipt = JSON.parse(readFileSync(resolve(link, 'link-result.json'), 'utf8'));
  const wasm = readFileSync(resolve(link, 'metered.wasm'));
  assert.equal(receipt.status,'PASS');
  assert.equal(receipt.scope, "sklearn_161_gaussian_nb_and_lloyd");
  assert.equal(receipt.builder_sha256, "649d56ad7574d6d33939e9ee212b4582a5590522124f40c19d980e34b6e895a4");
  assert.equal(receipt.kmeans_manifest_sha256, "8dbd62523bf6dfeea4d4d7300b9bc19bcc24a3dae82029de8916430d6855e448");
  assert.equal(receipt.hosted, false);
  assert.equal(receipt.guest_count,0);
  assert.equal(receipt.metered_sha256,hash(wasm));
  if (scoring || userJob) assert.equal(receipt.metered_sha256, "6f271516cf21d1d66272a33d55459a90ca5d7e9171998e721731bde907c915eb");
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
  const ok = result.exit_code === 0 && result.termination === null && result.stderr === ''
             && (userJob ? consistent(result.stdout) : result.stdout === expected) && result.fuel_used > 0 && result.fuel_used <= fuel;
  const record = {...identity, status:ok?(userJob?'COMPLETED':'PASS'):'FAIL', guest_count:1,
    wall_ms_including_compile:Math.round(performance.now()-start),
    stdout_bytes:Buffer.byteLength(result.stdout), stdout_sha256:hash(result.stdout), result};
  save('terminal.json',record);
  console.log(JSON.stringify(record));
  if (!ok) process.exitCode=1;
}
