import fs from 'node:fs';
import {gunzipSync} from 'node:zlib';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const [archive,work='.',mode='']=process.argv.slice(2);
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
const wasm=pin(root,'l1-scipy-special-sizeopt-abi.metered.wasm','bb878c60818deec9fc1fccbba1879b1a72ace341633ad28131740086095d2066');
const zip=gunzipSync(pin(root,'research-integrated-scipy.zip.gz','31fcbe2afc2f6297c52b00c71664528c99466ecded448b739b980f2175ffe559'),{maxOutputLength:50*1024*1024});
assert.equal(sha(zip),'1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362');
const code=pin(src,'scipy_sparse_csr_solve.py','1330a2a5416c8afef22fae3c8877bf0a494dbf59003ca7d2056a92596bbffe22').toString();
const input=pin(src,'sparse-input.json','66c76ccfd7948a3bed22212a3c1a8374698306d9e574aa563c3d93df7cd7ed70').toString();
const host=JSON.parse(pin(src,'host-scipy-1.17.0.json','d3876c691e198cba64b19f61ea22969735c1e9accebadc5cbfc4e29bbe2ef190').toString());
const removeMetric=x=>{ const {residual_inf,...rest}=x; return rest; };
if(mode==='--verify-only'){
 console.log(JSON.stringify({verified:true,guest_starts:0,source_sha256:sha(code),host_sha256:sha(JSON.stringify(host))}));
 process.exit(0);
}
globalThis.fetch=()=>{throw Error('offline sparse acceptance, no network');};
const {createWasiRunner}=await import(pathToFileURL(path.join(root,shim)).href);
const run=createWasiRunner(new WebAssembly.Module(wasm),zip);
const started=performance.now();
const out=run(code,{fuel:650_000_000,workspaceFiles:[{name:'sparse-input.json',content:input}]});
const elapsed_ms=performance.now()-started;
const settled=out.exit_code===0&&out.stderr===''&&out.termination===null;
const data=settled?JSON.parse(out.stdout):out.stdout;
let verified=false;
if(settled){
 try{
  assert.deepEqual(removeMetric(data.sparse),removeMetric(host.sparse));
  assert.deepEqual(removeMetric(data.legacy_2x2),removeMetric(host.legacy_2x2));
  assert(Number.isFinite(data.sparse.residual_inf)&&data.sparse.residual_inf>=0&&data.sparse.residual_inf<=1e-12);
  assert(Number.isFinite(data.legacy_2x2.residual_inf)&&data.legacy_2x2.residual_inf>=0&&data.legacy_2x2.residual_inf<=1e-12);
  assert.deepEqual(data.package,{scipy:'1.18.1',numpy:'2.5.4'});
  verified=true;
 }catch(error){console.error(error.message);}
}
console.log(JSON.stringify({
 scope:'local archived narrow SciPy WasI SuperLU; no hosted, legacy-wheels, or FEM parity',
 verified, wasm_sha256:sha(wasm),stdlib_sha256:sha(zip),source_sha256:sha(code),input_sha256:sha(input),
 stdout_sha256:sha(out.stdout),stdout_bytes:Buffer.byteLength(out.stdout),elapsed_ms,guest_starts:1,
 exit_code:out.exit_code,stderr:out.stderr,termination:out.termination,fuel_used:out.fuel_used,
 python_version:out.python_version,readback:data
}));
assert(verified,'archived sparse result did not match; see receipt');
