import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const [archive,projection,work='.',mode='']=process.argv.slice(2);
assert(archive&&projection,'usage: node verify_pandas_wasi.mjs ARCHIVE XARRAY_ARTIFACTS WORK');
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
const dir='kmeans-v56/v54-dist/server/wasi';
const shim=dir+'/site-wasi-runtime.mjs';
pin(root,shim,'4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5');
pin(root,dir+'/shim/package.json','4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c');
const lib=path.join(root,dir,'shim/dist');
const entries=fs.readdirSync(lib,{withFileTypes:true});
assert(entries.length===9&&entries.every(e=>e.isFile()));
const inventory=entries.map(e=>e.name).sort().map(n=>[n,sha(fs.readFileSync(path.join(lib,n)))]);
assert.equal(sha(JSON.stringify(inventory)),'699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9');
const prepared=path.resolve(projection);
const assets=pin(prepared,'paired-plot-assets.bin','4e7ca73111eb681e91889c923f5d646ea33d91a7356d8c3564e24522eadb8776');
const p=JSON.parse(pin(root,'kmeans-v56/runtime-archive.json','4564d0d078787e2a80160853585b7f78c8d6763ada820f70cde593a3c948b038').toString());
const wasm=pin(root,'kmeans-v56/metered.wasm','03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652');
const zip=pin(prepared,'test-xarray-complete-stdlib.zip','af6ae2865ca2a7ccde7400435ce62a387b7cf12ffe3c9b265166ac1ddc92437b');
const source=pin(src,'pandas_labeled_table.py','4cea3d65880a22ddc41c3dced259ffee66adc8321b5a7025b34af20434e15aa9').toString();
const input=pin(src,'table-input.json','484d0e252c3ee3d1c3c0be2623cdedc1179cd85d7c2882085a21f21e5b462499').toString();
const host=JSON.parse(pin(src,'host-pandas-2.2.3.json','2a04258b66f3c9e9ab29c40462ba9b8c55ff96c761683e86bd131d4614ce7680').toString());
assert.equal(host.package.pandas,'2.2.3');
const sorted=value=>Array.isArray(value)?value.map(sorted):
 value!==null&&typeof value==='object'?Object.fromEntries(Object.keys(value).sort().map(k=>[k,sorted(value[k])])):value;
const expected=JSON.stringify(sorted({
 ...host.result, duplicate_lookup_refused:true,package:{pandas:'3.1.0',numpy:'2.5.4'}
}));
if(mode==='--verify-only'){
 console.log(JSON.stringify({verified:true,guest_starts:0,source_sha256:sha(source),expected_stdout_sha256:sha(expected)}));
 process.exit(0);
}
globalThis.fetch=()=>{throw Error('offline acceptance, no network');};
const {createWasiRunner}=await import(pathToFileURL(path.join(root,shim)).href);
const run=createWasiRunner(new WebAssembly.Module(wasm),zip,assets,p.paths);
const started=performance.now();
const out=run(source,{fuel:650_000_000,workspaceFiles:[{name:'table-input.json',content:input}]});
const elapsed_ms=performance.now()-started;
const verified=out.exit_code===0&&out.stderr===''&&out.termination===null&&out.stdout===expected;
console.log(JSON.stringify({
 scope:'local archived pandas 3.1.0 WASI and loose host legacy pandas 2.2.3 API parity; no file IO/hosted parity',
 verified, wasm_sha256:sha(wasm),stdlib_sha256:sha(zip),source_sha256:sha(source),input_sha256:sha(input),
 stdout_sha256:sha(out.stdout),stdout_bytes:Buffer.byteLength(out.stdout),elapsed_ms,guest_starts:1,
 exit_code:out.exit_code,stderr:out.stderr,termination:out.termination,fuel_used:out.fuel_used,
 python_version:out.python_version,readback:verified?JSON.parse(out.stdout):out.stdout
}));
assert(verified,'guest output not exact; see recorded result');
