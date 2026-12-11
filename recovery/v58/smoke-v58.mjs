import {createHash} from 'node:crypto';
import {createReadStream,readFileSync} from 'node:fs';
import {Readable} from 'node:stream';
import assert from 'node:assert/strict';
import {loadPinnedRuntimeZIP} from '../../dist/server/wasi/pinned-archive.mjs';
import {createWasiRunner} from '../../dist/server/wasi/site-wasi-runtime.mjs';
const s=JSON.parse(readFileSync('fixtures/site-wasi/runtime-archive.json','utf8'));
const targets=[...s.python.suffix_overlay.parts,s.fonts];
const keys=['zip-head','zip-tail','fonts'];
const getResults=[];
const prefix='research-runner/runtime-archive/v1/';
const bucket={async get(key){
  const i=targets.findIndex(x=>prefix+(x.sha256??x.compressed_sha256)===key);
  if(i===-1)return null;
  getResults.push(keys[i]);
  return {size:targets[i].bytes??targets[i].compressed_bytes,body:Readable.toWeb(createReadStream('recovered/'+(i===2?'v43':'v56')+'/'+keys[i]+'.bin',{highWaterMark:64*1024}))};
}};
class DigestStream extends WritableStream{
  constructor(name){
    assert.equal(name,'SHA-256');const hash=createHash('sha256');
    let resolve,reject;const digest=new Promise((ok,no)=>{resolve=ok;reject=no;});
    super({write(c){hash.update(c)},close(){resolve(hash.digest())},abort(c){reject(c)}});
    this.digest=digest;
  }
}
const wrong={get:k=>k===prefix+s.python.suffix_overlay.parts[1].sha256?null:bucket.get(k)};
await assert.rejects(loadPinnedRuntimeZIP(wrong,s.python,DigestStream),/runtime_part_missing/);
await assert.rejects(loadPinnedRuntimeZIP(bucket,{...s.python,zip_sha256:'0'.repeat(64)},DigestStream),/runtime_zip_wrong_hash/);
getResults.length=0;
const zip=await loadPinnedRuntimeZIP(bucket,s.python,DigestStream);
const fonts=await loadPinnedRuntimeZIP(bucket,s.fonts,DigestStream);
assert.deepEqual(getResults,keys);
const candidate=new WebAssembly.Module(readFileSync('dist/server/wasi/python315-metered.wasm'));
const run=createWasiRunner(candidate,zip,fonts,s.paths);
const output=run(readFileSync(process.argv[2],'utf8'));
assert.equal(output.exit_code,0,JSON.stringify(output));
console.log(JSON.stringify({serial_objects:getResults,result:output.stdout,fuel:output.fuel_used}));
