import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readdirSync,readFileSync} from "node:fs";
import {join,resolve} from "node:path";
import {pathToFileURL} from "node:url";
const [work,assetDirectory]=process.argv.slice(2);
assert(work&&assetDirectory,"usage: node verify_prior_wasi.mjs CANDIDATE_DIR PINNED_RUNTIME_DIR");
const dir=resolve(assetDirectory);
const sha=b=>createHash("sha256").update(b).digest("hex");
function pin(base,name,expected){
  const data=readFileSync(join(base,name));
  assert.equal(sha(data),expected,"wrong "+name);
  return data;
}
const candidate=pin(work,"bundle-a.zip","1cc38ec21dd68f923aa7c519a42abf80c8ceb7bd4f2c372bb416a173d1a2bf60");
const canary=pin(work,"canary.py","322dbe8cc4d32c6fce9232ea7df0e64487fd621b6426af99981c7afef2d21c54");
const wasm=pin(dir,"l1-numpy-metered.wasm","ff58ba1edd26d03dedc25d1e80399101f31c8b8e46236cf05133c0c76c60331f");
const std=pin(dir,"python315-l1.zip","6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276");
let shim=pin(dir,"shim-candidate/runtime.mjs","e549fe0e91cd3d6a0d76399a5d1e77589785e29cbf5d51d6cf1a3c86daa39ef3").toString();
const lib=join(dir,"shim-candidate/shim/dist");
const files=readdirSync(lib,{withFileTypes:true});
assert(files.length===9&&files.every(e=>e.isFile()));
assert.equal(sha(JSON.stringify(files.map(f=>f.name).sort().map(n=>[n,sha(readFileSync(join(lib,n)))]))),
 "699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9");
const change=(a,b)=>{
  assert.equal(shim.split(a).length,2);
  shim=shim.replace(a,b);
};
change("'./shim/dist/index.js'",JSON.stringify(pathToFileURL(join(lib,"index.js")).href));
change("fuel=650_000_000,workspaceFiles","fuel=650_000_000,workspaceFiles,fixtureZip");
change("  const wasi=new WASI",`  if(!(fixtureZip instanceof Uint8Array)||fixtureZip.length!==133844)throw Error('invalid fixed package');
  fds.push(new PreopenDirectory('/dependency',[['sortedcontainers.zip',new File(fixtureZip,{readonly:true})]]));
  const wasi=new WASI`);
globalThis.fetch=()=>{throw Error("offline fixture, no network");};
const {createWasiRunner}=await import("data:text/javascript;base64,"+Buffer.from(shim).toString("base64"));
const run=createWasiRunner(new WebAssembly.Module(wasm),new Uint8Array(std));
const prefix="import sys\nsys.path.insert(0,'/dependency/sortedcontainers.zip')\nimport sortedcontainers\nassert sortedcontainers.__version__=='2.4.0'\nassert sortedcontainers.__file__.startswith('/dependency/sortedcontainers.zip/')\n";
const t=performance.now();
const result=run(prefix+canary.toString(),{fixtureZip:new Uint8Array(candidate)});
assert.equal(result.exit_code,0,result.stderr);
assert.equal(result.stderr,"");
assert.deepEqual(JSON.parse(result.stdout),{
  key_counts:[[4,3],[6,1],[7,1],[9,2],[11,1]],median:6,unique_after_drop:9,
  upper_rank_4:5,window:[4,4,6,7,9]});
console.log(JSON.stringify({scope:"actual_prior_wasi_with_local_readonly_zip_adapter_not_hosted",
  package_sha256:sha(candidate),canary_sha256:sha(canary),guest_source_sha256:sha(prefix+canary.toString()),
  stdout_bytes:Buffer.byteLength(result.stdout),stdout_sha256:sha(result.stdout),
  python:result.python_version,fuel:result.fuel_used,elapsed_ms:Math.round(performance.now()-t),
  result:JSON.parse(result.stdout)}));
