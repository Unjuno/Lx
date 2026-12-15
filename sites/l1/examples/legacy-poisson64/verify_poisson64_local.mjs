// Offline one-guest qualification for the historical, read-only project mount.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';

const [, , runtimeArg] = process.argv;
if (!runtimeArg)
  throw Error('usage: verify_poisson64_local.mjs LEGACY_RUNTIME_DIR');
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
const source=readFileSync(new URL('./wasi_legacy_poisson64.py',import.meta.url),'utf8');
assert.equal(hash(wasm),'03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652');
assert.equal(hash(stdlib),'b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1');
assert.equal(hash(source),'8675538411b42130a37fc435f5dc71d66bf299adeb63907800d84283419c7e91');
const empty=Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]);
const {createWasiRunner}=await import(pathToFileURL(loader).href);
const run=createWasiRunner(new WebAssembly.Module(wasm),stdlib,new Uint8Array(0),empty);
const result=run(source,{fuel:450_000_000});
const receipt={scope:'archived_local_wasi_legacy_poisson64_numerical_substitute',
  guest_starts:1,original_pyamg_api_run:false,
  wasm_sha256:hash(wasm),python_zip_sha256:hash(stdlib),source_sha256:hash(source),
  fuel_cap:450000000,stdout_sha256:hash(result.stdout),stdout_bytes:Buffer.byteLength(result.stdout),
  ...result};
if(result.exit_code!==0 || result.termination!==null || result.stderr!==''){
  console.log(JSON.stringify({...receipt,outcome:'guest_failed_not_pass'}));
  process.exitCode=1;
}else{
  assert.ok(receipt.stdout_bytes<4000&&result.stdout.endsWith('\n'));
  assert.equal(result.stdout.split('\n').length,2);
  const x=JSON.parse(result.stdout);
  assert.deepEqual(x.shape,[64,64]);
  assert.equal(x.unknowns,4096);
  assert.equal(x.rhs_bytes,32768);
  assert.equal(x.rhs_nonzeros,252);
  assert.equal(x.rhs_sum,256);
  assert.equal(x.rhs_squared_norm,264);
  assert.equal(x.rhs_sha256,'82fb9f0845c56c938efe3909e4e60096e7f4da21e886b66edce58893d56a657a');
  assert.equal(x.pyamg_ran,false);
  assert.ok(x.relative_residual_l2>=0&&x.relative_residual_l2<1e-9);
  assert.ok(x.max_solution_error>=0&&x.max_solution_error<1e-7);
  console.log(JSON.stringify({...receipt,outcome:'legacy_numerical_gates_local_pass'}));
}
