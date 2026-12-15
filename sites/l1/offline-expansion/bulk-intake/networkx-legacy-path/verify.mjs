import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readdirSync,readFileSync,statSync} from 'node:fs';
import {dirname,join,resolve} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';

const [runtime,batch]=process.argv.slice(2);
assert(runtime&&batch&&process.argv.length===4,'usage: node verify.mjs ARCHIVED_PREFLIGHT LEGACY_BATCH_ZIP_GZ');
const here=dirname(fileURLToPath(import.meta.url));
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
function pin(path,digest){
  const bytes=readFileSync(path);
  assert.equal(sha(bytes),digest,'wrong SHA-256: '+path);
  return bytes;
}
const wasm=pin(join(runtime,'l1-numpy-metered.wasm'),'ff58ba1edd26d03dedc25d1e80399101f31c8b8e46236cf05133c0c76c60331f');
assert.equal(statSync(batch).size,16_527_849);
const gzip=pin(batch,'89133e50063713f3ac4c741daf9aad7da5dc372e15dad8f28c4e2e9c080b6503');
const stdlib=gunzipSync(gzip,{maxOutputLength:16_757_400});
assert.equal(stdlib.length,16_757_400);
assert.equal(sha(stdlib),'a6d036aba55ba3b02d0d2ecfc75b28c97bddf70dc0aa87d47d539a0b61bb8e37');
let shim=pin(join(runtime,'shim-candidate/runtime.mjs'),'e549fe0e91cd3d6a0d76399a5d1e77589785e29cbf5d51d6cf1a3c86daa39ef3').toString();
const dist=join(resolve(runtime),'shim-candidate/shim/dist');
const files=readdirSync(dist,{withFileTypes:true});
assert(files.length===9&&files.every(f=>f.isFile()));
assert.equal(sha(JSON.stringify(files.map(x=>x.name).sort().map(n=>[n,sha(readFileSync(join(dist,n)))]))),
 '699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9');
const shimPath="'./shim/dist/index.js'";
assert.equal(shim.split(shimPath).length,2);
shim=shim.replace(shimPath,JSON.stringify(pathToFileURL(join(dist,'index.js')).href));
globalThis.fetch=()=>{throw Error('archived offline verification');};
const {createWasiRunner}=await import('data:text/javascript;base64,'+Buffer.from(shim).toString('base64'));
const run=createWasiRunner(new WebAssembly.Module(wasm),new Uint8Array(stdlib));
const source=pin(join(here,'networkx_canary.py'),'a83823aa143a02919618d6e36d177c288eee5d2f064928badb62d1f644be8b63').toString('utf8');
const started=performance.now();
const result=run(source);
assert.equal(result.exit_code,0,JSON.stringify(result));
assert.equal(result.termination,null);
assert.equal(result.stderr,'');
const expected=JSON.stringify({disconnected_raises:true,edges:[[0,1],[1,2],[2,3]],length:3,networkx:'3.7',path:[0,1,2,3]})+'\n';
assert.equal(result.stdout,expected);
console.log(JSON.stringify({scope:'archived_local_wasi_only_no_hosted_route',python:result.python_version,exit_code:result.exit_code,
 source_sha256:sha(source),stdout_sha256:sha(result.stdout),stdout_bytes:Buffer.byteLength(result.stdout),
 stderr_bytes:Buffer.byteLength(result.stderr),elapsed_ms:Math.round(performance.now()-started),
 fuel:result.fuel_used,values:JSON.parse(result.stdout)}));
