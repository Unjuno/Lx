import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readdirSync,readFileSync,statSync} from 'node:fs';
import {dirname,join,resolve} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';

const [runtime,archive]=process.argv.slice(2);
assert(runtime&&archive&&process.argv.length===4,'usage: node verify.mjs ARCHIVED_PREFLIGHT PINNED_PYYAML_ZIP');
const here=dirname(fileURLToPath(import.meta.url));
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
function pin(path,digest){
  const bytes=readFileSync(path);
  assert.equal(sha(bytes),digest,'wrong SHA-256: '+path);
  return bytes;
}
assert.equal(statSync(archive).size,41_591);
const dependency=pin(archive,'6f20a732bb21a02270d8b2f75a710be13a0a5c80ed0c228c3f825da945ad7e3a');
const wasm=pin(join(runtime,'l1-numpy-metered.wasm'),'ff58ba1edd26d03dedc25d1e80399101f31c8b8e46236cf05133c0c76c60331f');
const stdlib=pin(join(runtime,'python315-l1.zip'),'6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276');
let shim=pin(join(runtime,'shim-candidate/runtime.mjs'),'e549fe0e91cd3d6a0d76399a5d1e77589785e29cbf5d51d6cf1a3c86daa39ef3').toString();
const dist=join(resolve(runtime),'shim-candidate/shim/dist');
const files=readdirSync(dist,{withFileTypes:true});
assert(files.length===9&&files.every(f=>f.isFile()));
assert.equal(sha(JSON.stringify(files.map(x=>x.name).sort().map(n=>[n,sha(readFileSync(join(dist,n)))]))),
 '699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9');
function swap(a,b){assert.equal(shim.split(a).length,2);shim=shim.replace(a,b);}
swap("'./shim/dist/index.js'",JSON.stringify(pathToFileURL(join(dist,'index.js')).href));
swap('fuel=650_000_000,workspaceFiles','fuel=650_000_000,workspaceFiles,localPinnedDependency');
swap('  const wasi=new WASI',`  if(!(localPinnedDependency instanceof Uint8Array))throw Error('wrong fixture');
  fds.push(new PreopenDirectory('/work',[['dependency-pyyaml-6.0.4.zip',new File(localPinnedDependency,{readonly:true})]]));
  const wasi=new WASI`);
globalThis.fetch=()=>{throw Error('archived offline verification');};
const {createWasiRunner}=await import('data:text/javascript;base64,'+Buffer.from(shim).toString('base64'));
const run=createWasiRunner(new WebAssembly.Module(wasm),new Uint8Array(stdlib));
const code=pin(join(here,'pyyaml_canary.py'),'9b08c4b79a3c2d39035548a72efc26b933c81246113e2baea045637f13b44431').toString('utf8');
const source='import sys\nDEPENDENCY="/work/dependency-pyyaml-6.0.4.zip"\nsys.path.insert(0,DEPENDENCY)\n'+code;
const started=performance.now();
const result=run(source,{localPinnedDependency:new Uint8Array(dependency)});
assert.equal(result.exit_code,0,JSON.stringify(result));
assert.equal(result.termination,null);
assert.equal(result.stderr,'');
const expected='{"config":{"run":"007","solver":{"baseline":null,"damping":0.125,"enabled":true,"grid":[0,0.5,1.0],"mode":"off","series":["α","yes"],"steps":3}},"legacy":{"name":"job","ratio":0.5,"steps":[{"n":2,"run":"a"},{"ok":true,"run":"b"}],"when":null},"libyaml":false,"types":{"run":"str","solver":{"baseline":"NoneType","damping":"float","enabled":"bool","grid":["int","float","float"],"mode":"str","series":["str","str"],"steps":"int"}},"unregistered_tag":"ConstructorError","yaml":"6.0.4"}';
assert.equal(result.stdout,expected);
console.log(JSON.stringify({scope:'archived_local_wasi_only_no_hosted_route',python:result.python_version,exit_code:result.exit_code,
 source_sha256:sha(source),stdout_sha256:sha(result.stdout),stdout_bytes:Buffer.byteLength(result.stdout),
 stderr_bytes:Buffer.byteLength(result.stderr),elapsed_ms:Math.round(performance.now()-started),
 fuel:result.fuel_used,values:JSON.parse(result.stdout)}));
