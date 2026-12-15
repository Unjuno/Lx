import fs from 'node:fs';
import {gunzipSync} from 'node:zlib';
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
const wasm=pin(root,'l1-scipy-special-sizeopt-abi.metered.wasm','bb878c60818deec9fc1fccbba1879b1a72ace341633ad28131740086095d2066');
const zip=gunzipSync(pin(root,'research-integrated-scipy.zip.gz','31fcbe2afc2f6297c52b00c71664528c99466ecded448b739b980f2175ffe559'),{maxOutputLength:50*1024*1024});
assert.equal(sha(zip),'1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362');
const code=`
import json,numpy,scipy
try:
    from scipy.interpolate import interp1d
except ModuleNotFoundError as error:
    print(json.dumps({"analysis_started":False,"missing":error.name,
        "numpy":numpy.__version__,"scipy":scipy.__version__},sort_keys=True,separators=(",",":")),end="")
else:
    raise AssertionError("dependency present: blocker outdated")
`;
globalThis.fetch=()=>{throw Error('offline no network');};
const {createWasiRunner}=await import(pathToFileURL(path.join(root,shim)).href);
const run=createWasiRunner(new WebAssembly.Module(wasm),zip);
const out=run(code,{fuel:650_000_000});
const proof=JSON.parse(out.stdout);
assert.equal(out.exit_code,0,JSON.stringify(out));
assert.equal(out.stderr,'');
assert.equal(out.termination,null);
assert.deepEqual(proof,{analysis_started:false,missing:'scipy.interpolate',numpy:'2.5.4',scipy:'1.18.1'});
console.log(JSON.stringify({scope:'real lean archived WASI dependency check only; not interpolation success',
  wasm_sha256:sha(wasm),stdlib_sha256:sha(zip),probe_sha256:sha(code),stdout_sha256:sha(out.stdout),
  stdout_bytes:Buffer.byteLength(out.stdout),guest_starts:1,fuel_used:out.fuel_used,exit0:out.exit_code===0,
  termination:out.termination,stderr:out.stderr,proof}));
