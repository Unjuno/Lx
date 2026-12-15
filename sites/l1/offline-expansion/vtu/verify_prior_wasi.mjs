import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const [archive,work='.']=process.argv.slice(2);
assert(archive,'usage: node verify_prior_wasi.mjs ARCHIVED_WASI WORK');
const src=path.resolve(work);
const root=path.resolve(archive);
const sha=b=>createHash('sha256').update(b).digest('hex');
function pin(d,n,h){
 const p=path.join(d,n);
 assert(fs.lstatSync(p).isFile(),'not a regular file '+n);
 const b=fs.readFileSync(p);
 assert.equal(sha(b),h,'pin mismatch '+n);
 return b;
}
const shim='shim-candidate/runtime.mjs';
pin(root,shim,'e549fe0e91cd3d6a0d76399a5d1e77589785e29cbf5d51d6cf1a3c86daa39ef3');
pin(root,'shim-candidate/shim/package.json','4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c');
const lib=path.join(root,'shim-candidate/shim/dist');
const entries=fs.readdirSync(lib,{withFileTypes:true});
assert(entries.length===9&&entries.every(e=>e.isFile()));
const inventory=entries.map(e=>e.name).sort().map(n=>[n,sha(fs.readFileSync(path.join(lib,n)))]);
assert.equal(sha(JSON.stringify(inventory)),'699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9');
const wasm=pin(root,'l1-numpy-metered.wasm','ff58ba1edd26d03dedc25d1e80399101f31c8b8e46236cf05133c0c76c60331f');
const zip=pin(root,'python315-l1.zip','6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276');
const code=pin(src,'wasi_vtu_mesh.py','623cb6421c150411c1898d79fbcdf469e2f160ffd52669ca613b7861c795d3e2').toString();
const stdout=pin(src,'expected-stdout.json','eeab058b869bd691aee6c7fb3bc9b407f04ae47b905e7d9ebfa798c556407fba').toString();
const vtu=pin(src,'sample-roundtrip.vtu','9e6f817ec361ad414bc0eac93827cd275c621a003ee3e81b54b6d04c27ab5129');
globalThis.fetch=()=>{throw Error('offline canary, no network');};
const {createWasiRunner}=await import(pathToFileURL(path.join(root,shim)).href);
const run=createWasiRunner(new WebAssembly.Module(wasm),zip);
const started=performance.now();
const out=run(code,{fuel:650_000_000});
const elapsed_ms=performance.now()-started;
assert.equal(out.exit_code,0,JSON.stringify(out));
assert.equal(out.stderr,'');
assert.equal(out.termination,null);
assert.equal(out.stdout,stdout);
const {vtu_b64,...summary}=JSON.parse(out.stdout);
const bytes=Buffer.from(vtu_b64,'base64');
assert.equal(bytes.toString('base64'),vtu_b64);
assert.deepEqual(bytes,vtu);
assert.equal(summary.sha256,sha(bytes));
assert.equal(summary.byte_length,bytes.length);
console.log(JSON.stringify({scope:'real_local_archived_WASI_only_not_v71_or_meshio',
 wasm_sha256:sha(wasm),stdlib_sha256:sha(zip),source_sha256:sha(code),
 stdout_sha256:sha(out.stdout),stdout_bytes:Buffer.byteLength(out.stdout),
 elapsed_ms,guest_starts:1,exit_code:out.exit_code,stderr:out.stderr,termination:out.termination,
 fuel_used:out.fuel_used,python_version:out.python_version,summary}));
