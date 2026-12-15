// Offline one-guest qualification for the historical, read-only project mount.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';

const [, , runtimeArg, distArg, localArg, action = "--verify-only"] = process.argv;
if (!runtimeArg || !distArg || !localArg || !["--verify-only","--run-new"].includes(action) || process.argv.length > 6)
  throw Error('usage: verify_knn.mjs LEGACY_RUNTIME_DIR DIST_DIR LOCAL_WORK_DIR [--verify-only|--run-new]');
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
const dist=(f)=>readFileSync(resolve(distArg,f)), local=(f)=>readFileSync(resolve(localArg,f));
const wasmPacked=dist('metered.wasm.gz');
assert.equal(hash(wasmPacked),'bcfabf7a203dcbceb54b05764e6a9519470b60cbb84ddc6edd2153c60234bb0c');
const wasm=gunzipSync(wasmPacked,{maxOutputLength:64*1024*1024});
assert.equal(hash(wasm),'57725f4dbeb6cff303383e0ed5823f57bd3b3c0298b915ee5d8c8e65370a7db7');
const provenance=JSON.parse(local('package-evidence.json').toString('utf8'));
assert.equal(provenance.prior_zip_sha256,'0de7855f5eee7fd9ea4c7bdefccd970d0a3b60b53079126ffdcfaf61b81a752d');
assert.equal(provenance.prior_entries_preserved,2686);
assert.equal(provenance.new_entries,2687);
assert.equal(provenance.added_payload_sha256,'a815c83209b066419dfacef05af505c33d4abf1c58bb6d0a4af67206d21dc89a');
assert.equal(provenance.added_member,'scipy/spatial/__init__.py');
assert.equal(provenance.wasm_preserved,true);
const expectedZip='17e4ab661d118734e07537a1113f74bebb1fdeaa1f06d87e392cfe861e48a79e';
const expectedGzip='0c7148b0f7b8808a21af33c15a25a2146194460d6e1b03ecee671199133d7425';
assert.equal(provenance.new_archive_sha256,expectedZip);
assert.equal(provenance.new_gz_sha256,expectedGzip);
assert.equal(provenance.new_archive_bytes,17168097);
const z=local('ckdtree-candidate.zip.gz');
assert.equal(z.byteLength,16922790);
assert.equal(hash(z),expectedGzip);
const lib=gunzipSync(z,{maxOutputLength:32*1024*1024});
assert.equal(hash(lib),expectedZip);
assert.equal(lib.byteLength,provenance.new_archive_bytes);
const original=local('legacy_v51.py').toString('utf8'), src=local('knn_guest.py').toString('utf8');
assert.equal(hash(original),'3c2fdaea6441be74814b7eb37923e1776239094f6d35426279ef6bc1ff30c7eb');
assert.equal(hash(src),'04509073c8e63c1e662c23d3a18621c231f17fae7c7247ef1aee59ed6096cb75');
assert.ok(src.startsWith(original));
const last=dist('lp-result.log');
assert.equal(hash(last),'b0aa8c020357546ae7da1700482f1e1afa9fdab3bd6eaa39030a05c4ea22f2bb');
const p=JSON.parse(last);
assert.equal(p.candidate_wasm_sha256,hash(wasm));
assert.equal(p.candidate_zip_sha256,provenance.prior_zip_sha256);
assert.equal(p.equal_import_abi,true);assert.equal(p.equal_export_abi,true);
assert.deepEqual(p.wasm_limits,{memory:{min:640,max:1536},autostart:false});
if (action === "--verify-only") {
  console.log(JSON.stringify({verified:true, guest_starts:0, candidate_wasm_sha256:hash(wasm), candidate_zip_sha256:expectedZip}));
  process.exit(0);
}
const mod=new WebAssembly.Module(wasm);
assert.ok(WebAssembly.Module.exports(mod).some(x=>x.name==='__l1_remaining'&&x.kind==='global'));
const empty=Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]);
const {createWasiRunner}=await import(pathToFileURL(loader).href);
const run=createWasiRunner(mod,lib,new Uint8Array(0),empty);
const fuel=650000000,start=performance.now();
const job=run(src,{fuel});
const receipt={scope:'offline_archived_LX_WASI_real_cKDTree_v51_input',guest_starts:1,
    historical_source_sha256:hash(original),source_sha256:hash(src),candidate_wasm_sha256:hash(wasm),
    candidate_zip_sha256:hash(lib),candidate_zip_bytes:lib.byteLength,wasm_limits:p.wasm_limits,fuel_cap:fuel,
    guest_wall_ms:Math.round(performance.now()-start),stdout_sha256:hash(job.stdout),
    stdout_bytes:Buffer.byteLength(job.stdout),stderr_sha256:hash(job.stderr),stderr_bytes:Buffer.byteLength(job.stderr),...job};
console.log(JSON.stringify(receipt));
if(job.exit_code!==0 || job.termination!==null || job.stderr!=='' || receipt.stdout_bytes>4000)
    process.exitCode=1;
