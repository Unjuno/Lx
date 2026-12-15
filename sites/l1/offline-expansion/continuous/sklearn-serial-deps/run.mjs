// One fixed, read-only guest. The caller supplies an unused receipt directory.
// Pinned legacy A loader/shim and no-plot tables match the CMA-ES recipe.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync, writeFileSync, mkdirSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';

if (process.argv.length !== 6)
  throw Error('usage: node run.mjs PAIR_A_DIR METERED_WASM PROJECT_ZIP NEW_RECEIPT_DIR');
const [runtime, wasmArg, dependencyArg, target] = process.argv.slice(2).map(p => resolve(p));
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
const wasm = readFileSync(wasmArg);
const stdlib = gunzipSync(readFileSync(resolve(runtime, 'research-integrated.zip.gz')),{maxOutputLength:64*1024*1024});
const dependency = readFileSync(dependencyArg);
const source = readFileSync(new URL('./probe.py', import.meta.url), 'utf8');
assert.equal(hash(wasm), 'ce30780e142b45951d69e6f67ddb84b8b06462e6f856b8b1b476807171edc365');
assert.equal(hash(stdlib), 'b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1');
assert.equal(hash(dependency), '40086b84f61d9376eb06cc953872483f3af632257d8e4e0831310b8e981e30b0');
assert.equal(hash(source), '6ef78b71af0b165e05881a18eb6e323685747442d8553ba61a80755688e1d18d');
const fuel = 350_000_000;
const identity = {
  scope: 'local_wasi_sklearn_donor_serial_joblib_and_threadpoolctl_import', hosted: false, fresh_guest_count: 1,
  wasm_sha256: hash(wasm), stdlib_sha256: hash(stdlib), loader_sha256: loaderSha,
  project_bytes: dependency.length, project_sha256: hash(dependency),
  fixed_sha256: hash(source), runner_sha256: hash(readFileSync(new URL(import.meta.url))),
  node: process.version, fuel_cap: fuel
};
mkdirSync(target);
writeFileSync(resolve(target, 'started.json'), JSON.stringify(identity) + '\n', {flag:'wx'});
const start = performance.now();
const noPlot = Object.fromEntries([['matplotlibrc', [0, 0]],
  ...Array.from({length: 203}, (_, i) => ['unused'+i, [0, 0]])]);
const {createWasiRunner} = await import(pathToFileURL(loader).href);
const run = createWasiRunner(new WebAssembly.Module(wasm), stdlib, new Uint8Array(0), noPlot);
const result = run(source, {fuel, projectFiles:[{name:'project.zip', data:dependency}]});
const record = {...identity, wall_ms_including_compile: Math.round(performance.now()-start),
  stdout_bytes: Buffer.byteLength(result.stdout), stdout_sha256: hash(result.stdout), result};
writeFileSync(resolve(target, 'terminal.json'), JSON.stringify(record,null,2) + '\n', {flag:'wx'});
console.log(JSON.stringify(record));
assert.equal(result.exit_code, 0);
assert.equal(result.termination, null);
assert.equal(result.stderr, '');
assert.equal(result.stdout, 'PASS: official joblib serial [4, 9, 25]; threadpoolctl import only\n');
