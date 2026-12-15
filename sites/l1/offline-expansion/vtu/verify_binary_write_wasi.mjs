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
const code=pin(src,'wasi_vtu_binary_write.py','20151edc01738f3811059ed4e020d36c8614e398cc97b5321fae32ea7f60686b').toString();
const shape=pin(src,'binary-write-input.json','0f76792e79ccbf796219520c7146b93f0932a9fb3fa6436ecdd7fcd3262e9b8f').toString();
const pinnedOutput=pin(src,'binary-write-output.vtu','c54ade957bc06e7e65cfa866362e1344698d5014b99ffc1d036a24d310ff1f57');
const boot=`from pathlib import Path
import sys, types
_m = types.ModuleType("wasi_vtu_mesh")
_src = Path("/work/ascii1.py").read_bytes() + Path("/work/ascii2.py").read_bytes()
exec(compile(_src, "wasi_vtu_mesh.py", "exec"), _m.__dict__)
sys.modules[_m.__name__] = _m
`;
const exam=`
import hashlib,json
mesh=json.loads(Path("/work/mesh.json").read_bytes())
output=write_vtu_binary(mesh)
p=[[i%32,i//32,-0.0 if i==5 else (i%4)*.25] for i in range(1024)]
cells=[]
for y in range(31):
    for x in range(31):
        a=y*32+x
        cells.extend(([a,a+1,a+32],[a+1,a+33,a+32]))
stress=write_vtu_binary({"points":p,"triangles":cells,
    "point_data":{"temperature":[-0.0 if i==0 else (i-700)/8 for i in range(1024)]},
    "cell_data":{"pressure":[(6-i)/4 for i in range(1922)]}})
print(json.dumps({
  "vtu_b64":base64.b64encode(output).decode("ascii"),
  "size":len(output),"sha256":hashlib.sha256(output).hexdigest(),
  "stress_size":len(stress),"stress_sha256":hashlib.sha256(stress).hexdigest()
},sort_keys=True,separators=(",",":")),end="")
`;
const payload=boot+code+'\n'+exam;
if(mode==='--verify-only'){
 console.log(JSON.stringify({verified:true,guest_starts:0,source_sha256:sha(code),payload_sha256:sha(payload)}));
 process.exit(0);
}
globalThis.fetch=()=>{throw Error('offline canary, no network');};
const {createWasiRunner}=await import(pathToFileURL(path.join(root,shim)).href);
const run=createWasiRunner(new WebAssembly.Module(wasm),zip);
const started=performance.now();
const out=run(payload,{fuel:650_000_000,workspaceFiles:[
 {name:'ascii1.py',content:ascii.slice(0,5000)},
 {name:'ascii2.py',content:ascii.slice(5000)},
 {name:'mesh.json',content:shape},
]});
const elapsed_ms=performance.now()-started;
assert.equal(out.exit_code,0,JSON.stringify(out));
assert.equal(out.stderr,'');
assert.equal(out.termination,null);
const parsed=JSON.parse(out.stdout);
const bytes=Buffer.from(parsed.vtu_b64,'base64');
assert.equal(bytes.toString('base64'),parsed.vtu_b64);
assert.equal(bytes.length,parsed.size);
assert.equal(sha(bytes),parsed.sha256);
assert.deepEqual(bytes,pinnedOutput);
assert.equal(parsed.stress_size,20854);
assert.equal(parsed.stress_sha256,'85d2faba448c3fa2fa97644c3f0c5c08834ab074a187f1b807e8022439a98d7b');
fs.writeFileSync(path.join(src,'replayed-binary-output.vtu'),bytes,{flag:'wx'});
const {vtu_b64,...readback}=parsed;
console.log(JSON.stringify({
 scope:'one real offline archived WASI writer, full tiny VTU bytes, larger mesh digest; not hosted',
 wasm_sha256:sha(wasm),stdlib_sha256:sha(zip),source_sha256:sha(code),ascii_source_sha256:sha(ascii),
 payload_sha256:sha(payload),source_input_sha256:sha(shape),payload_bytes:Buffer.byteLength(payload),
 stdout_sha256:sha(out.stdout),stdout_bytes:Buffer.byteLength(out.stdout),
 elapsed_ms,guest_starts:1,exit_code:out.exit_code,stderr:out.stderr,termination:out.termination,
 fuel_used:out.fuel_used,python_version:out.python_version,readback
}));
