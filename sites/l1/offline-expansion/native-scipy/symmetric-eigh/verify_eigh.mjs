// Offline one-guest qualification for the historical, read-only project mount.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';

const [, , runtimeArg, distArg, guestArg] = process.argv;
if (!runtimeArg || !distArg || !guestArg)
  throw Error('usage: verify_eigh.mjs LEGACY_RUNTIME_DIR DIST_DIR GUEST_SOURCE');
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
const dist=(f)=>readFileSync(resolve(distArg,f));
const packed=dist('lx-highs-fft-57725f4d.wasm.gz'), packedLib=dist('lx-highs-fft-0de7855f.zip.gz');
assert.equal(hash(packed),'bcfabf7a203dcbceb54b05764e6a9519470b60cbb84ddc6edd2153c60234bb0c');
assert.equal(hash(packedLib),'b4ae65c80a80c7bf134a2a473f6c93770dfb749b4f7e0c4fd23369e313191471');
const wasm=gunzipSync(packed,{maxOutputLength:64*1024*1024});
const lib=gunzipSync(packedLib,{maxOutputLength:32*1024*1024});
assert.equal(wasm.byteLength,59621439);assert.equal(lib.byteLength,17167873);
assert.equal(hash(wasm),'57725f4dbeb6cff303383e0ed5823f57bd3b3c0298b915ee5d8c8e65370a7db7');
assert.equal(hash(lib),'0de7855f5eee7fd9ea4c7bdefccd970d0a3b60b53079126ffdcfaf61b81a752d');
const src=readFileSync(resolve(guestArg),'utf8');
assert.equal(hash(src),'7459b4a33298edfd8379b6bb08790699fa49350a5c04c9355a3df78ffe38cfbd');
const prior=JSON.parse(dist('earlier-lp-result.json').toString('utf8'));
assert.equal(hash(dist('earlier-lp-result.json')),'b0aa8c020357546ae7da1700482f1e1afa9fdab3bd6eaa39030a05c4ea22f2bb');
assert.equal(prior.candidate_wasm_sha256,hash(wasm));
assert.equal(prior.candidate_zip_sha256,hash(lib));
assert.equal(prior.equal_import_abi,true);
assert.equal(prior.equal_export_abi,true);
assert.deepEqual(prior.wasm_limits,{memory:{min:640,max:1536},autostart:false});
assert.equal(prior.exit_code,0);
const module=new WebAssembly.Module(wasm);
assert.ok(WebAssembly.Module.exports(module).some(x=>x.name==='__l1_remaining'&&x.kind==='global'));
const empty=Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]);
const {createWasiRunner}=await import(pathToFileURL(loader).href);
const run=createWasiRunner(module,lib,new Uint8Array(0),empty);
const fuel=650000000,start=performance.now();
const job=run(src,{fuel});
const receipt={
  scope:'offline_exact_recovered_LX_WASI_SciPy_standard_dense_eigh',
  guest_starts:1,source_sha256:hash(src),candidate_wasm_sha256:hash(wasm),candidate_zip_sha256:hash(lib),
  wasm_limits:prior.wasm_limits,fuel_cap:fuel,guest_wall_ms:Math.round(performance.now()-start),
  stdout_sha256:hash(job.stdout),stdout_bytes:Buffer.byteLength(job.stdout),
  stderr_sha256:hash(job.stderr),stderr_bytes:Buffer.byteLength(job.stderr),
  ...job,
};
console.log(JSON.stringify(receipt));
if(job.exit_code!==0 || job.termination!==null || job.stderr!=='' || receipt.stdout_bytes>4000)
  process.exitCode=1;
