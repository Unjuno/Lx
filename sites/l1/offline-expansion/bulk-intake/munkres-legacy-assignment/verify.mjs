import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readdirSync,readFileSync,statSync} from 'node:fs';
import {dirname,join,resolve} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';

const [runtime,archive]=process.argv.slice(2);
assert(runtime&&archive&&process.argv.length===4,'usage: node verify.mjs ARCHIVED_PREFLIGHT PINNED_MUNKRES_ZIP');
const here=dirname(fileURLToPath(import.meta.url));
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
function pin(path,digest){
  const bytes=readFileSync(path);
  assert.equal(sha(bytes),digest,'wrong SHA-256: '+path);
  return bytes;
}
assert.equal(statSync(archive).size,20_231);
const dependency=pin(archive,'dda7f106dbffefa6043469fadcf617366d0b5447ff31442b251bdee854120fa9');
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
  fds.push(new PreopenDirectory('/work',[['dependency-munkres-1.1.4.zip',new File(localPinnedDependency,{readonly:true})]]));
  const wasi=new WASI`);
globalThis.fetch=()=>{throw Error('archived offline verification');};
const {createWasiRunner}=await import('data:text/javascript;base64,'+Buffer.from(shim).toString('base64'));
const run=createWasiRunner(new WebAssembly.Module(wasm),new Uint8Array(stdlib));
const code=pin(join(here,'munkres_canary.py'),'00dcabd15d27664a4c7562c8c9deb59b798b3ae0f816581d7ddb2c5b99f913d4').toString('utf8');
const source='import sys\nDEPENDENCY="/work/dependency-munkres-1.1.4.zip"\nsys.path.insert(0,DEPENDENCY)\n'+code;
const started=performance.now();
const result=run(source,{localPinnedDependency:new Uint8Array(dependency)});
assert.equal(result.exit_code,0,JSON.stringify(result));
assert.equal(result.termination,null);
assert.equal(result.stderr,'');
const values=JSON.parse(result.stdout);
assert.equal(values.munkres,'1.1.4');
assert.deepEqual(Object.keys(values.cases),['square','tall','wide']);
const expected={
 square:{cost:9,optimal_assignments:[[[0,1],[1,0],[2,2]]]},
 wide:{cost:3,optimal_assignments:[[[0,1],[1,0]],[[0,2],[1,1]]]},
 tall:{cost:3,optimal_assignments:[[[0,1],[1,0]],[[1,1],[2,0]]]},
};
for(const [name,ref] of Object.entries(expected)){
  const actual=values.cases[name];
  assert.equal(actual.cost,ref.cost);
  assert.deepEqual(actual.optimal_assignments,ref.optimal_assignments);
  assert(ref.optimal_assignments.some(x=>JSON.stringify(x)===JSON.stringify(actual.assignment)));
}
console.log(JSON.stringify({scope:'archived_local_wasi_only_no_hosted_route',python:result.python_version,exit_code:result.exit_code,
 source_sha256:sha(source),stdout_sha256:sha(result.stdout),stdout_bytes:Buffer.byteLength(result.stdout),
 stderr_bytes:Buffer.byteLength(result.stderr),elapsed_ms:Math.round(performance.now()-started),
 fuel:result.fuel_used,values}));
