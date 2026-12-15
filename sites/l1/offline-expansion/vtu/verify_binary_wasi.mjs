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
const zip=pin(root,'python315-l1.zip','6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276');
const ascii=pin(src,'wasi_vtu_mesh.py','623cb6421c150411c1898d79fbcdf469e2f160ffd52669ca613b7861c795d3e2').toString();
const code=pin(src,'wasi_vtu_binary.py','018f86667d4a535ab18ab8ea243c2e8e0c8c9242a5233e7d53ba2fca2c146f29').toString();
const legacy=pin(src,'regenerated-legacy.vtu','8abb95bc728161ea985cf94bdf81b3bd261f7332a7554b9a8ecec40e4d6ae8bf').toString();
const stress=pin(src,'synthetic-two-block.vtu','c85598a8da817b2afbf09770196c010075abb19694ac1c823a2622c218dce14e').toString();
const expected=pin(src,'expected-binary-stdout.json','eab24ef85d7db6c39f56c8961122e52cd0eaa92812ed4741cfc18ba689eab215').toString();
const expectedSemantic=JSON.parse(expected);
assert.equal(expectedSemantic.legacy_metrics.points,3);
assert.equal(expectedSemantic.legacy_metrics.triangles,1);
assert.equal(expectedSemantic.legacy_metrics.field_sum,6);
assert.equal(expectedSemantic.stress_summary.points,1024);
assert.equal(expectedSemantic.stress_summary.triangles,1922);
assert.equal(expectedSemantic.stress_summary.signed_zero,true);
const files = [
 {name:'ascii1.py',content:ascii.slice(0,5000)},
 {name:'ascii2.py',content:ascii.slice(5000)},
 {name:'legacy.vtu',content:legacy},
 ...[stress.slice(0,7000),stress.slice(7000,14000),stress.slice(14000)].map((part,j)=>({name:'stress'+j+'.vtu',content:part})),
];
assert.equal(files.length,6);
assert(files.every(x=>Buffer.byteLength(x.content)<=8192));
const boot=`from pathlib import Path
import sys, types
_m = types.ModuleType("wasi_vtu_mesh")
_src = Path("/work/ascii1.py").read_bytes() + Path("/work/ascii2.py").read_bytes()
exec(compile(_src, "wasi_vtu_mesh.py", "exec"), _m.__dict__)
sys.modules[_m.__name__] = _m
`;
const exam=`
import hashlib, json, math
_lraw = Path("/work/legacy.vtu").read_bytes()
_legacy = read_vtu_binary(_lraw)
assert _legacy == _m.OLD_SAMPLE
_raw = b"".join(Path("/work/stress%d.vtu"%i).read_bytes() for i in range(3))
_stress = read_vtu_binary(_raw)
_signed = math.copysign(1,_stress["points"][5][2]) == math.copysign(1,_stress["point_data"]["temperature"][0]) == -1
try:
    read_vtu_binary(_lraw.replace(b'format="binary">',b'format="binary">%',1))
except ValueError:
    pass
else:
    raise AssertionError("corrupt Base64 accepted")
def _canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"))
print(_canonical({
 "legacy":_legacy,
 "legacy_metrics":{"field_sum":sum(_legacy["point_data"]["temperature"]),"points":len(_legacy["points"]),"triangles":len(_legacy["triangles"])},
 "stress_summary":{"mesh_sha256":hashlib.sha256(_canonical(_stress).encode()).hexdigest(),"points":len(_stress["points"]),"triangles":len(_stress["triangles"]),"signed_zero":_signed},
 "rejects_bad_base64":True
}),end="")
`;
const payload=boot+code+'\n'+exam;
assert(Buffer.byteLength(payload)<16384);
if(mode==='--verify-only'){
 console.log(JSON.stringify({verified:true,guest_starts:0,fixture_sha256:sha(legacy),stress_sha256:sha(stress),payload_sha256:sha(payload)}));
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
 scope:'one real offline archived WASI guest, regenerated legacy and synthetic stress, neither old archived file',
 wasm_sha256:sha(wasm),stdlib_sha256:sha(zip),source_sha256:sha(code),ascii_source_sha256:sha(ascii),
 payload_sha256:sha(payload),payload_bytes:Buffer.byteLength(payload),
 regenerated_fixture_sha256:sha(legacy),regenerated_fixture_bytes:Buffer.byteLength(legacy),
 stress_fixture_sha256:sha(stress),stress_fixture_bytes:Buffer.byteLength(stress),
 stdout_sha256:sha(out.stdout),stdout_bytes:Buffer.byteLength(out.stdout),
 elapsed_ms,guest_starts:1,exit_code:out.exit_code,stderr:out.stderr,termination:out.termination,
 fuel_used:out.fuel_used,python_version:out.python_version,readback:JSON.parse(out.stdout)
}));
