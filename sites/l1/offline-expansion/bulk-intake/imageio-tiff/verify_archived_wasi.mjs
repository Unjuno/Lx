import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readdirSync,readFileSync} from "node:fs";
import {dirname,join,resolve} from "node:path";
import {fileURLToPath,pathToFileURL} from "node:url";

const [archives,runtimeDir]=process.argv.slice(2);
assert(archives&&runtimeDir,"usage: node verify_archived_wasi.mjs STAGED_ZIPS PRIOR_PREFLIGHT");
const here=dirname(fileURLToPath(import.meta.url));
const runtime=resolve(runtimeDir);
const sha=value=>createHash("sha256").update(value).digest("hex");
function pin(file,digest){
  const bytes=readFileSync(file);
  assert.equal(sha(bytes),digest,"incorrect sha256: "+file);
  return bytes;
}
const packagePins=[
  ["imageio.zip","cb8610f8be9f844542ad15fb30d9bfc37f7bcae39ffb47ac4bc18d178ad445ac"],
  ["tifffile.zip","0b6de965a6809a0d6555314c1801763755ac4f754c9edd9c5fefbf638780ac0c"],
];
const packages=packagePins.map(([name,expected])=>[name,new Uint8Array(pin(join(archives,name),expected))]);
const oracle=pin(join(here,"fixture_oracle.py"),"0793bd7c3c8eec7b935e2a8cc90953adfcf8790e1b330e00199fc6ea8f98445c");
const code=pin(join(here,"roundtrip_canary.py"),"5a8a9e099d896870ed92aa3134b7fef4879a15e017d3becf401a064cf6f0e299");
const expected=pin(join(here,"expected-stdout.json"),"9ac3f12f5c3a91b49c02eb1a94e1a568b5293f74f6f9d70455cb80fff4dfb07b");
const wasm=pin(join(runtime,"l1-numpy-metered.wasm"),"ff58ba1edd26d03dedc25d1e80399101f31c8b8e46236cf05133c0c76c60331f");
const stdlib=pin(join(runtime,"python315-l1.zip"),"6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276");
let shim=pin(join(runtime,"shim-candidate/runtime.mjs"),"e549fe0e91cd3d6a0d76399a5d1e77589785e29cbf5d51d6cf1a3c86daa39ef3").toString();
const dist=join(runtime,"shim-candidate/shim/dist");
const files=readdirSync(dist,{withFileTypes:true});
assert(files.length===9&&files.every(f=>f.isFile()));
assert.equal(sha(JSON.stringify(files.map(x=>x.name).sort().map(n=>[n,sha(readFileSync(join(dist,n)))]))),
 "699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9");
function swap(a,b){assert.equal(shim.split(a).length,2);shim=shim.replace(a,b);}
swap("'./shim/dist/index.js'",JSON.stringify(pathToFileURL(join(dist,"index.js")).href));
swap("fuel=650_000_000,workspaceFiles","fuel=650_000_000,workspaceFiles,localFixtureZips");
swap("  const wasi=new WASI",`  if(!Array.isArray(localFixtureZips)||localFixtureZips.length!==2)throw Error('wrong fixture');
  fds.push(new PreopenDirectory('/dependency',localFixtureZips.map(([n,b])=>[n,new File(b,{readonly:true})])));
  const wasi=new WASI`);
globalThis.fetch=()=>{throw Error("archived offline verification");};
const {createWasiRunner}=await import("data:text/javascript;base64,"+Buffer.from(shim).toString("base64"));
const run=createWasiRunner(new WebAssembly.Module(wasm),new Uint8Array(stdlib));
const prefix=`import sys
SOURCE_ZIPS = ("/dependency/imageio.zip", "/dependency/tifffile.zip")
sys.path[:0]=list(SOURCE_ZIPS)
`;
const source=prefix+oracle.toString("utf8")+"\n"+code.toString("utf8");
const start=performance.now();
const result=run(source,{localFixtureZips:packages});
assert.equal(result.exit_code,0,result.stderr);
assert.equal(result.stderr,"");
assert.equal(result.termination,null);
assert.deepEqual(Buffer.from(result.stdout,"utf8"), expected);
console.log(JSON.stringify({scope:"archived_local_wasi_only_no_hosted_route",
  package_pins:packagePins, source_sha256:sha(source), stdout_sha256:sha(expected),
  stdout_bytes:expected.length, exit_code:result.exit_code, stderr_bytes:result.stderr.length,
  python:result.python_version, fuel:result.fuel_used, elapsed_ms:Math.round(performance.now()-start)}));
