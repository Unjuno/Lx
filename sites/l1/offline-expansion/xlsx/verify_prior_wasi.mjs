import fs from 'node:fs';
import {inflateSync} from 'node:zlib';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const [archive,work='.',mode='']=process.argv.slice(2);
assert(archive,'usage: node verify_prior_wasi.mjs ARCHIVED_WASI WORK [--verify-only]');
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
const metadata=JSON.parse(pin(src,'projection.json','72a1c0ee9e840223b7ee04a8a6e76fc96504acbacd165a5b2a2d9f0ff8631854').toString());
assert.equal(metadata.base_sha256,'6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276');
assert.equal(metadata.donor_sha256,'fe65b62b1742c8368a1b669bc8d11fd9ad85515efaa8d4456bb88aeaa6416be4');
const zip=pin(src,'wasi-test-stdlib.zip',metadata.sha256);
const code=pin(src,'wasi_xlsx_workflow.py','a3bb11ded67aba98aebe4259e474ae8e0f0115afed2929a36ea8e8abeba55a1d').toString();
const workbook=pin(src,'legacy-sheet.xlsx.b64','9c9d61cb7e4ea2acd77d61d667c54d37bdb7b98035ca79e6892aaa3f76ad642a').toString();
const sample=pin(src,'legacy-samples.json','401592ba6d3e44c4697ec7f6e2c8500d8114f2b1b14d49e8cc1c1fb547f01040').toString();
const expected=Buffer.from(pin(src,'expected-workbook.xlsx.b64','ab571fe867bafd66fcda45d0ae01ebfd145209199d107a18481e482e4a643078').toString().trim(),'base64');
const duplicate=pin(src,'duplicate-sheet-data.xlsx.b64','208fe711cb088341073619c879894ac09513993f3fd3c4b529edd55e4aee112d').toString();
const payload=code+"\n_bad = base64.b64decode(Path(\"/work/duplicate-sheet-data.xlsx.b64\").read_bytes().strip(), validate=True)\ntry:\n    run_workflow(_bad, Path(\"/work/legacy-samples.json\").read_bytes())\nexcept ValueError as exc:\n    require(str(exc) == \"exactly one worksheet data block\", \"wrong duplicate rejection\")\nelse:\n    raise AssertionError(\"duplicate worksheet data was accepted\")\n";
if(mode==='--verify-only'){
 console.log(JSON.stringify({verified:true,guest_starts:0,source_sha256:sha(code),xlsx_sha256:sha(expected),...metadata}));
 process.exit(0);
}
globalThis.fetch=()=>{throw Error('offline acceptance, no network');};
const {createWasiRunner}=await import(pathToFileURL(path.join(root,shim)).href);
const run=createWasiRunner(new WebAssembly.Module(wasm),zip);
const started=performance.now();
const out=run(payload,{fuel:650_000_000,workspaceFiles:[
 {name:'legacy-sheet.xlsx.b64',content:workbook},
 {name:'legacy-samples.json',content:sample},
 {name:'duplicate-sheet-data.xlsx.b64',content:duplicate},
]});
const elapsed_ms=performance.now()-started;
assert.equal(out.exit_code,0,JSON.stringify(out));
assert.equal(out.stderr,'');
assert.equal(out.termination,null);
const env=JSON.parse(out.stdout);
assert.equal(env.openpyxl,'3.1.5');
assert(Buffer.byteLength(out.stdout)<4000);
const zipped=Buffer.from(env.xlsx_zlib_b64,'base64');
assert.equal(zipped.toString('base64'),env.xlsx_zlib_b64);
const output=inflateSync(zipped,{maxOutputLength:16*1024});
assert.deepEqual(output,expected);
assert.equal(env.raw_bytes,output.length);
assert.equal(env.sha256,sha(output));
fs.writeFileSync(path.join(src,'recovered-wasi-final.xlsx'),output,{flag:'wx'});
console.log(JSON.stringify({
 scope:'offline archived real WASI, two mounted input bytes, stdout envelope not hosted named output',
 wasm_sha256:sha(wasm),stdlib_sha256:sha(zip),source_sha256:sha(code),payload_sha256:sha(payload),
 input_workbook_sha256:sha(Buffer.from(workbook.trim(),'base64')), input_samples_sha256:sha(sample),
 negative_xlsx_sha256:sha(Buffer.from(duplicate.trim(),'base64')),
 negative_xlsx_bytes:Buffer.from(duplicate.trim(),'base64').length,negative_expected:'exactly one worksheet data block',
 stdout_sha256:sha(out.stdout),stdout_bytes:Buffer.byteLength(out.stdout),
 result_xlsx_sha256:sha(output),result_xlsx_bytes:output.length,
 elapsed_ms,guest_starts:1,exit_code:out.exit_code,stderr:out.stderr,termination:out.termination,
 fuel_used:out.fuel_used,python_version:out.python_version,openpyxl:env.openpyxl, et_xmlfile:'2.0.0'
}));
