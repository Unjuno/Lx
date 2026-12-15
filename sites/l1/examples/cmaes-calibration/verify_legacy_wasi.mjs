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
// This retained local runtime's sibling shim must come from the reviewed stage.
const {createWasiRunner} = await import(pathToFileURL(loader).href);
const wasm = gunzipSync(readFileSync(resolve(runtime, 'python315-metered.wasm.gz')));
const stdlib = gunzipSync(readFileSync(resolve(runtime, 'research-integrated.zip.gz')));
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
