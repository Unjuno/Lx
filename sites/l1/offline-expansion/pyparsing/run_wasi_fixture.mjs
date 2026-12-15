import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import path from 'node:path';
import {pathToFileURL} from 'node:url';

const [archiveDirectory,replayDirectory='.',mode]=process.argv.slice(2);
assert(archiveDirectory && (mode===undefined||mode==='--verify-only'),
  'usage: node run_wasi_fixture.mjs ARCHIVED_WASI FIXTURE_DIR [--verify-only]');
const root=path.resolve(archiveDirectory);
const replay=path.resolve(replayDirectory);
const sha=b=>createHash('sha256').update(b).digest('hex');
function pin(base,name,expected){
 const file=path.join(base,name);
 assert(fs.lstatSync(file).isFile(),'not a regular file '+name);
 const bytes=fs.readFileSync(file);
 assert.equal(sha(bytes),expected,'pin mismatch '+name);
 return bytes;
}
const shimSHA='e549fe0e91cd3d6a0d76399a5d1e77589785e29cbf5d51d6cf1a3c86daa39ef3';
const distSHA='699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9';
const shimFile='shim-candidate/runtime.mjs';
pin(root,shimFile,shimSHA);
pin(root,'shim-candidate/shim/package.json','4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c');
const lib=path.join(root,'shim-candidate/shim/dist');
const entries=fs.readdirSync(lib,{withFileTypes:true});
assert(entries.length===9&&entries.every(e=>e.isFile()),'unexpected shim inventory');
const inventory=entries.map(e=>e.name).sort().map(n=>[n,sha(fs.readFileSync(path.join(lib,n)))]);
assert.equal(sha(JSON.stringify(inventory)),distSHA,'shim dist pin mismatch');
const wasm=pin(root,'l1-numpy-metered.wasm','ff58ba1edd26d03dedc25d1e80399101f31c8b8e46236cf05133c0c76c60331f');
const zip=pin(replay,'test-stdlib-with-pyparsing.zip','9d3978f07206fd7254c1de3988bb948599312d8f089b59ba94f22a2be78f3f44');
const plan=JSON.parse(pin(replay,'projection-manifest.json','02119aabdc70a5e7194bea82ff674a33c4ac02c1e18653f6260543400ed6ec07').toString());
assert.equal(plan.target_sha256,sha(zip));
const src=pin(replay,'wasi_pyparsing_expression.py','0d3b33405aa93e38fb227c6f5622cb7d4c1623e69f31f63b0f87ec1d561ed418').toString();
const expected=pin(replay,'expected-stdout.json','3ec2293fb25d51f7ea40f6b9c1478e4671dba1fc2d346010c34726bbdab0e8dd').toString();

if(mode==='--verify-only'){
 console.log(JSON.stringify({scope:'verified_replay_inputs_only',shimSHA,distSHA,files:entries.length,guest_starts:0}));
}else{
 globalThis.fetch=()=>{throw Error('offline fixture, no network');};
 const {createWasiRunner}=await import(pathToFileURL(path.join(root,shimFile)).href);
 const run=createWasiRunner(new WebAssembly.Module(wasm),zip);
 const start=performance.now();
 const out=run(src,{fuel:650_000_000});
 const elapsed_ms=performance.now()-start;
 assert.equal(out.exit_code,0,JSON.stringify(out));
 assert.equal(out.termination,null);
 assert.equal(out.stderr,'');
 assert.equal(out.stdout,expected);
 console.log(JSON.stringify({scope:'real_local_WASI_projected_stdlib_not_v71_or_external_bundle',
  wasm_sha256:sha(wasm),projection_sha256:sha(zip),archive_sha256:plan.archive_sha256,
  base_sha256:plan.base_sha256,source_sha256:sha(src),stdout_sha256:sha(out.stdout),
  stdout_bytes:Buffer.byteLength(out.stdout),shim_runtime_sha256:shimSHA,shim_dist_inventory_sha256:distSHA,
  elapsed_ms,guest_starts:1,...out}));
}
