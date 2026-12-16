// Dry-run by default. One fixed weighted GaussianNB training and prediction.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync, writeFileSync, mkdirSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';

const args = process.argv.slice(2);
const execute = args.at(-1) === '--run';
if (execute) args.pop();
if (args.length !== 5)
  throw Error('usage: node run_gaussian.mjs PAIR_A LINK_DIR PROJECT_ZIP SERIAL_ZIP NEW_RECEIPT [--run]');
const [runtime, link, projectArg, serialArg, target] = args.map(p => resolve(p));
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
const project = readFileSync(projectArg), dependencies = readFileSync(serialArg);
const stdlib = gunzipSync(readFileSync(resolve(runtime, 'research-integrated.zip.gz')),
                          {maxOutputLength:64*1024*1024});
const source = readFileSync(new URL('./gaussian_fixture.py', import.meta.url), 'utf8');
assert.equal(hash(stdlib), 'b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1');
assert.equal(hash(project), 'd8695681057c9e2ee4752c458574fd53fef834eb56f2adf89f14450a357216e8');
assert.equal(hash(dependencies), '40086b84f61d9376eb06cc953872483f3af632257d8e4e0831310b8e981e30b0');
assert.equal(hash(source), 'd6a10487464f16399863f188ec3cd9acf2342da1403b5e2ae42fab2d86e0aea7');
assert(project.length <= 256 * 1024 && dependencies.length <= 256 * 1024);
assert(Buffer.byteLength(source) <= 16 * 1024);
const expected = "GaussianNB 1.6.1 [6.0, 7.0] [-2, 7, -2, 7, -2, 7, 7, -2]\np7 0.00018373 0.99795063 0.34759669 0.88807574 0.26717742 0.74094518 0.95688940 0.31654954\n";
const fuel = 650_000_000;
const identity = {
  scope: 'lx_offline_sklearn_161_weighted_gaussian_nb', hosted: false, fuel_cap: fuel,
  project_sha256: hash(project), dependencies_sha256: hash(dependencies),
  fixed_sha256: hash(source), expected_stdout_sha256: hash(expected),
  stdlib_sha256: hash(stdlib), loader_sha256: loaderSha,
  runner_sha256:hash(readFileSync(new URL(import.meta.url))), node:process.version
};
if (!execute) {
  console.log(JSON.stringify({...identity, stage:"input_check_only", native_checked:false, guest_count:0}));
} else {
  const receipt = JSON.parse(readFileSync(resolve(link, 'link-result.json'), 'utf8'));
  const wasm = readFileSync(resolve(link, 'metered.wasm'));
  assert.equal(receipt.status,'PASS');
  assert.equal(receipt.guest_count,0);
  assert.equal(receipt.metered_sha256,hash(wasm));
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
             && result.stdout === expected && result.fuel_used > 0 && result.fuel_used <= fuel;
  const record = {...identity, status:ok?'PASS':'FAIL', guest_count:1,
    wall_ms_including_compile:Math.round(performance.now()-start),
    stdout_bytes:Buffer.byteLength(result.stdout), stdout_sha256:hash(result.stdout), result};
  save('terminal.json',record);
  console.log(JSON.stringify(record));
  if (!ok) process.exitCode=1;
}
