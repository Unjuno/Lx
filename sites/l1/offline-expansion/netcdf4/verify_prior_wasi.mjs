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
const shim='shim-candidate/runtime.mjs';
pin(root,shim,'e549fe0e91cd3d6a0d76399a5d1e77589785e29cbf5d51d6cf1a3c86daa39ef3');
pin(root,'shim-candidate/shim/package.json','4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c');
const lib=path.join(root,'shim-candidate/shim/dist');
const entries=fs.readdirSync(lib,{withFileTypes:true});
assert(entries.length===9&&entries.every(e=>e.isFile()));
const inventory=entries.map(e=>e.name).sort().map(n=>[n,sha(fs.readFileSync(path.join(lib,n)))]);
assert.equal(sha(JSON.stringify(inventory)),'699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9');
const wasm=pin(root,'l1-numpy-metered.wasm','ff58ba1edd26d03dedc25d1e80399101f31c8b8e46236cf05133c0c76c60331f');
const manifest=JSON.parse(pin(src,'projection.json','9d64eee2b3bc646d51f4d4e9457ffe67408b5bafa0678969ed94bbb9a3d889f2').toString());
assert.equal(manifest.base,'6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276');
assert.equal(manifest.pyfive_commit,'f693c130712371094f5bf92ec62bc9363f2c074c');
const zip=pin(src,'test-netcdf-stdlib.zip',manifest.sha256);
const code=pin(src,'wasi_netcdf4_grid.py','872843b07c9079f14c9c3624f05c096a4aca47388ede8bf71900f2b9c830bbbf').toString();
const fixtureHashes=[
 ['legacy-shape.nc','f6868cfa8a9a95e0298ea143d79cae4ca510143269597b48759291e1c54cd5e2'],
 ['signed-synthetic.nc','4fdd844381ca736c30c4c13e158e2ed4e6e1ed7ebf708711cf12984c0262c538'],
 ['uncompressed-control.nc','64357b36b322c8abb21b32639a7fc085c1e14681180a2658bd156a4b1aa3a6d7'],
];
const expected=pin(src,'expected-stdout.json','c49990b2db69df25e74159bd6a489bfadd6bd5a7e02b97f8a0b278003648a856').toString();
const files=fixtureHashes.flatMap(([n,p],i)=>{
 const b64=pin(src,n,p).toString('base64');
 return [{name:`fixture-${i}-0.b64`,content:b64.slice(0,7000)},
         {name:`fixture-${i}-1.b64`,content:b64.slice(7000)}];
});
assert.equal(files.length,6);
assert(files.every(x=>x.content.length<=8192));
const payload=code+`
import base64, json, sys
from pathlib import Path
assert sys.platform == "wasi" and "/python315.zip/pyfive/" in pyfive.__file__
def _fixture(i):
    chunks=[Path(f"/work/fixture-{i}-{j}.b64").read_bytes() for j in (0,1)]
    return base64.b64decode(b"".join(chunks),validate=True)
a = read_verified_netcdf4(_fixture(0))
b = read_verified_netcdf4(_fixture(1))
try:
    read_verified_netcdf4(_fixture(2))
except ValueError as exc:
    require(str(exc)=="required shuffle and DEFLATE filters absent","unexpected negative case")
else:
    raise AssertionError("no filter accepted")
try:
    read_verified_netcdf4(_fixture(0)[:-1])
except ValueError as exc:
    require(str(exc)=="untrusted NetCDF4 fixture","unexpected rejection")
else:
    raise AssertionError("truncated file accepted")
print(json.dumps({"legacy_grid":a,"signed_grid":b,"uncompressed_rejected":True,"truncated_rejected":True},
                 sort_keys=True,separators=(",",":")),end="")
`;
if(mode==='--verify-only'){
 console.log(JSON.stringify({verified:true,guest_starts:0,payload_sha256:sha(payload),stdlib_sha256:sha(zip),expected_stdout_sha256:sha(expected)}));
 process.exit(0);
}
globalThis.fetch=()=>{throw Error('offline canary, no network');};
const {createWasiRunner}=await import(pathToFileURL(path.join(root,shim)).href);
const run=createWasiRunner(new WebAssembly.Module(wasm),zip);
const started=performance.now();
const out=run(payload,{fuel:650_000_000,workspaceFiles:files});
const elapsed_ms=performance.now()-started;
assert.equal(out.exit_code,0,JSON.stringify(out));
assert.equal(out.stderr,'');
assert.equal(out.termination,null);
assert.equal(out.stdout,expected);
console.log(JSON.stringify({
 scope:'offline WASI actual NetCDF4 recovery; regenerated old schema, not original binary',
 wasm_sha256:sha(wasm),stdlib_sha256:sha(zip),source_sha256:sha(code),payload_sha256:sha(payload),
 stdout_sha256:sha(out.stdout),stdout_bytes:Buffer.byteLength(out.stdout),
 input_fixture_hashes:fixtureHashes,elapsed_ms,guest_starts:1,exit_code:out.exit_code,
 stderr:out.stderr,termination:out.termination,fuel_used:out.fuel_used,
 python_version:out.python_version,pyfive_commit:manifest.pyfive_commit,readback:JSON.parse(out.stdout)
}));
