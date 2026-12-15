// Offline one-guest qualification for the historical, read-only project mount.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';

const [, , runtimeArg, dependencyArg] = process.argv;
if (!runtimeArg || !dependencyArg)
  throw Error('usage: verify_legacy_wasi.mjs LEGACY_RUNTIME_DIR EXACT_CMAES_ZIP');
const runtime = resolve(runtimeArg);
const hash = x => createHash('sha256').update(x).digest('hex');
const loader = resolve(runtime, 'site-wasi-runtime.mjs');
assert.equal(hash(readFileSync(loader)), 'a457750026b2f1e8cad2ab8f707895e7ea2d267415ec9066a1b9dea940a1bb83');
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
const wasm = gunzipSync(readFileSync(resolve(runtime, 'python315-metered.wasm.gz')),{maxOutputLength:64*1024*1024});
const stdlib = gunzipSync(readFileSync(resolve(runtime, 'research-integrated.zip.gz')),{maxOutputLength:64*1024*1024});
const dependency = readFileSync(dependencyArg);
const fixed = readFileSync(new URL('./wasi_cmaes_calibration.py', import.meta.url), 'utf8');
assert.equal(hash(wasm), '03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652');
assert.equal(hash(stdlib), 'b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1');
assert.equal(hash(dependency), '89b948ca1b70a61411ba35740ab8deb327e0e9e57bec8ced73d3e79db09ad70f');
assert.equal(hash(fixed), 'fecc8f1df4ba0916b605d6b8e165743d1577351750268bec32bc6ed686bc2b9e');
const plain = 'WASI_ZIP_PREFIX = "/work/dependency-"';
assert.equal(fixed.split(plain).length, 2);
const source = "import sys; sys.path.insert(0, '/work/project.zip')\n"
  + fixed.replace(plain, 'WASI_ZIP_PREFIX = "/work/project.zip/cmaes/"');
assert.equal(hash(source), '1ea5fe94aff05cb62c870c7c220cef5ff2be04acaf50a47a5dbdfbeacaadeffc');
const noPlot = Object.fromEntries([['matplotlibrc', [0, 0]],
  ...Array.from({length: 203}, (_, i) => ['unused'+i, [0, 0]])]);
const {createWasiRunner} = await import(pathToFileURL(loader).href);
const run = createWasiRunner(new WebAssembly.Module(wasm), stdlib, new Uint8Array(0), noPlot);
const result = run(source, {
  fuel: 450_000_000, projectFiles: [{name: 'project.zip', data: dependency}],
});
assert.equal(result.exit_code, 0, JSON.stringify(result));
assert.equal(result.termination, null);
assert.equal(result.stderr, '');
const record = JSON.parse(result.stdout);
assert.equal(record.cmaes, '0.13.1');
assert.ok(record.gap >= -2e-12 && record.gap <= 1e-5);
assert.ok(record.max_parameter_error <= .002 && record.evaluations <= 385);
console.log(JSON.stringify({scope: 'local_wasi_legacy_project_mount_no_plot',
  wasm_sha256: hash(wasm), python_zip_sha256: hash(stdlib),
  dependency_sha256: hash(dependency), original_source_sha256: hash(fixed),
  invoked_source_sha256: hash(source), stdout_sha256: hash(result.stdout),
  stdout_bytes: Buffer.byteLength(result.stdout), ...result}));
