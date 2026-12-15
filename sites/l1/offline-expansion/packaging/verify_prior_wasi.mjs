import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readdirSync,readFileSync} from "node:fs";
import {dirname,join,resolve} from "node:path";
import {fileURLToPath,pathToFileURL} from "node:url";

const [archive,runtimeDirectory]=process.argv.slice(2);
assert(archive&&runtimeDirectory,"usage: node verify_prior_wasi.mjs FIXED_PACKAGE_ZIP PINNED_RUNTIME_DIR");
const here=dirname(fileURLToPath(import.meta.url));
const runtime=resolve(runtimeDirectory);
const sha=b=>createHash("sha256").update(b).digest("hex");
function pin(path,expected) {
  const data=readFileSync(path);
  assert.equal(sha(data),expected,"unexpected SHA-256: "+path);
  return data;
}
const bundle=pin(archive,"c62d37163e0d1ba34ba53cadbad8178121646b757cba04f7b1d18e26e6405cc0");
const canary=pin(join(here,"canary.py"),"792996ac136d6aa0479fe2d62873f9c55b8c54ed02c89fde175e53fe300a11a0");
const expected=pin(join(here,"expected-stdout.json"),"e791d5036e75541d1f42a6f10ad2e7b7de68070e1be899f0813d21726bf68b16");
const wasm=pin(join(runtime,"l1-numpy-metered.wasm"),"ff58ba1edd26d03dedc25d1e80399101f31c8b8e46236cf05133c0c76c60331f");
const stdlib=pin(join(runtime,"python315-l1.zip"),"6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276");
let shim=pin(join(runtime,"shim-candidate/runtime.mjs"),"e549fe0e91cd3d6a0d76399a5d1e77589785e29cbf5d51d6cf1a3c86daa39ef3").toString();
const shimDist=join(runtime,"shim-candidate/shim/dist");
const files=readdirSync(shimDist,{withFileTypes:true});
assert(files.length===9&&files.every(e=>e.isFile()));
assert.equal(sha(JSON.stringify(files.map(f=>f.name).sort().map(n=>[n,sha(readFileSync(join(shimDist,n)))]))),
 "699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9");

function replaceOne(a,b) {
  assert.equal(shim.split(a).length,2);
  shim=shim.replace(a,b);
}
replaceOne("'./shim/dist/index.js'",JSON.stringify(pathToFileURL(join(shimDist,"index.js")).href));
replaceOne("fuel=650_000_000,workspaceFiles","fuel=650_000_000,workspaceFiles,fixtureZip");
replaceOne("  const wasi=new WASI",`  if(!(fixtureZip instanceof Uint8Array)||fixtureZip.length!==135907)throw Error('invalid fixed package');
  fds.push(new PreopenDirectory('/dependency',[['packaging.zip',new File(fixtureZip,{readonly:true})]]));
  const wasi=new WASI`);
globalThis.fetch=()=>{throw Error("offline fixture, no network");};
const {createWasiRunner}=await import("data:text/javascript;base64,"+Buffer.from(shim).toString("base64"));
const run=createWasiRunner(new WebAssembly.Module(wasm),new Uint8Array(stdlib));

const prefix=`import sys, zipimport
archive = "/dependency/packaging.zip"
sys.path.insert(0, archive)
import packaging, packaging.specifiers, packaging.requirements
assert packaging.__version__ == "26.4"
for module in (packaging, packaging.specifiers, packaging.requirements):
    assert module.__file__.startswith(archive + "/packaging/")
    assert isinstance(module.__loader__, zipimport.zipimporter)
`;
const source=prefix+canary.toString("utf8");
const start=performance.now();
const result=run(source,{fixtureZip:new Uint8Array(bundle)});
assert.equal(result.exit_code,0,result.stderr);
assert.equal(result.termination,null);
assert.equal(result.stderr,"");
assert.deepEqual(Buffer.from(result.stdout,"utf8"),expected);
console.log(JSON.stringify({
  scope:"archived_real_wasi_local_readonly_source_zip_not_hosted",
  zip_sha256:sha(bundle),zip_bytes:bundle.length,canary_sha256:sha(canary),
  guest_source_sha256:sha(source),stdout_bytes:expected.length,stdout_sha256:sha(expected),
  python:result.python_version,fuel:result.fuel_used,elapsed_ms:Math.round(performance.now()-start),
  version:"26.4",origin:"upstream_release_source",wheel_verified:false
}));
