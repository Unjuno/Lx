import fs from 'node:fs';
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
const dir='kmeans-v56/v54-dist/server/wasi';
const shim=dir+'/site-wasi-runtime.mjs';
pin(root,shim,'4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5');
pin(root,dir+'/shim/package.json','4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c');
const lib=path.join(root,dir,'shim/dist');
const entries=fs.readdirSync(lib,{withFileTypes:true});
assert(entries.length===9&&entries.every(e=>e.isFile()));
const inventory=entries.map(e=>e.name).sort().map(n=>[n,sha(fs.readFileSync(path.join(lib,n)))]);
assert.equal(sha(JSON.stringify(inventory)),'699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9');
const assets=pin(src,'paired-plot-assets.bin','4e7ca73111eb681e91889c923f5d646ea33d91a7356d8c3564e24522eadb8776');
const p=JSON.parse(pin(root,'kmeans-v56/runtime-archive.json','4564d0d078787e2a80160853585b7f78c8d6763ada820f70cde593a3c948b038').toString());
const wasm=pin(root,'kmeans-v56/metered.wasm','03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652');
const zip=pin(src,'test-xarray-complete-stdlib.zip','af6ae2865ca2a7ccde7400435ce62a387b7cf12ffe3c9b265166ac1ddc92437b');
const manifest=pin(src,'projection.json','b22e286c2bd7e3fddbba34bb20d1818743d0e0e0dd35f7f070bf446743043796');
const source=pin(src,'wasi_xarray_groupby.py','ec06b04914bb6433510579119ea622b48297ac95acc123db336c235187a36263').toString();
const input=pin(src,'labeled-input.json','ff916c1e9730546037d3e04ba0532c86e7ac8ed05001326265f5ab679c83629a').toString();
const expected=pin(src,'expected-stdout.json','99eca0615f84e106ca6063de4dc9353b629be0984450b5c6de7cba7a0f8df4c8').toString();
if(mode==='--verify-only'){
 console.log(JSON.stringify({verified:true,guest_starts:0,source_sha256:sha(source),projection_sha256:sha(manifest)}));
 process.exit(0);
}
globalThis.fetch=()=>{throw Error('offline replay, no network');};
const {createWasiRunner}=await import(pathToFileURL(path.join(root,shim)).href);
const run=createWasiRunner(new WebAssembly.Module(wasm),zip,assets,p.paths);
const started=performance.now();
const out=run(source,{fuel:650_000_000,workspaceFiles:[{name:'labeled-input.json',content:input}]});
const elapsed_ms=performance.now()-started;
const verified=out.exit_code===0&&out.stderr===''&&out.termination===null&&out.stdout===expected;
console.log(JSON.stringify({
 scope:'local archived metered WASI with pinned same-version xarray donor, not hosted',
 verified, plot_assets_sha256:sha(assets),paired_runner_sha256:sha(fs.readFileSync(path.join(root,shim))),wasm_sha256:sha(wasm),stdlib_sha256:sha(zip),source_sha256:sha(source),input_sha256:sha(input),
 stdout_sha256:sha(out.stdout),stdout_bytes:Buffer.byteLength(out.stdout),elapsed_ms,guest_starts:1,
 exit_code:out.exit_code,stderr:out.stderr,termination:out.termination,fuel_used:out.fuel_used,
 python_version:out.python_version,readback:verified?JSON.parse(out.stdout):out.stdout
}));
assert(verified,'archived xarray grouped result did not match; output preceding');
