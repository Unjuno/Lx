import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,readdirSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {pathToFileURL} from 'node:url';

const [root,dir='.']=process.argv.slice(2);
assert(root,'usage: node verify_archived.mjs PINNED_ARCHIVE CASE_DIR');
const h=b=>createHash('sha256').update(b).digest('hex');
function pin(root,name,want){
  const b=readFileSync(join(root,name));
  assert.equal(h(b),want,name);
  return b;
}
const shim='shim-candidate/runtime.mjs';
pin(root,shim,'e549fe0e91cd3d6a0d76399a5d1e77589785e29cbf5d51d6cf1a3c86daa39ef3');
pin(root,'shim-candidate/shim/package.json','4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c');
const dist=join(root,'shim-candidate/shim/dist');
const files=readdirSync(dist,{withFileTypes:true});
assert(files.length===9&&files.every(a=>a.isFile()));
const inv=files.map(x=>x.name).sort().map(n=>[n,h(readFileSync(join(dist,n)))]);
assert.equal(h(JSON.stringify(inv)),'699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9');
const wasm=pin(root,'l1-numpy-metered.wasm','ff58ba1edd26d03dedc25d1e80399101f31c8b8e46236cf05133c0c76c60331f');
const zip=pin(root,'python315-l1.zip','6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276');
const src=pin(dir,'wasi_exact_arithmetic.py','c89026d249d5a2d562ea3cb6d53c50a8d657ed9ccb479fe00b0eeefd4edbfb44').toString();
const expected=pin(dir,'expected-stdout.json','ecfc0d60509e7adb202b253abeabc212604e384b5f369a236d848bcb25efd78a').toString();
globalThis.fetch=()=>{throw Error('offline fixture: no network')};
const {createWasiRunner}=await import(pathToFileURL(resolve(root,shim)).href);
const run=createWasiRunner(new WebAssembly.Module(wasm),zip);
const r=run(src,{fuel:150_000_000});
assert.equal(r.exit_code,0);
assert.equal(r.termination,null);
assert.equal(r.stderr,'');
assert.equal(r.stdout,expected);
console.log(JSON.stringify({scope:'actual archived local WASI; no original native package or hosted qualification',
    source_sha256:h(src),wasm_sha256:h(wasm),stdlib_sha256:h(zip),stdout_bytes:Buffer.byteLength(r.stdout),
    stdout_sha256:h(r.stdout),exit_code:r.exit_code,stderr:r.stderr,termination:r.termination,fuel:r.fuel_used,python:r.python_version}));
