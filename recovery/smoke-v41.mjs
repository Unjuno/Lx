import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {Readable} from 'node:stream';
import {createWasiRunner} from '../dist/server/wasi/site-wasi-runtime.mjs';
import {loadPinnedRuntimeZIP} from '../dist/server/wasi/pinned-archive.mjs';

class DigestStream extends WritableStream {
 constructor() {
  let resolve,reject;
  const h=createHash('sha256');
  super({write(c){h.update(c);},close(){resolve(h.digest());},abort(e){reject(e);}});
  this.digest=new Promise((r,j)=>{resolve=r;reject=j;});void this.digest.catch(()=>{});
 }
}
const read=(file)=>fs.readFileSync(new URL(file,import.meta.url));
const spec=JSON.parse(read('../fixtures/site-wasi/runtime-archive.json'));
const archive=new URL('../recovered/l1-runtime-v41.zip.gz',import.meta.url);
const store = new Map(); // separate empty restore-store fixture, not the production bucket
const key='research-runner/runtime-archive/v1/'+spec.compressed_sha256;
const bucket={get:async(name)=>store.get(name)?.()??null};
let started=0;
async function runOnce(){
 const zip=await loadPinnedRuntimeZIP(bucket,spec,DigestStream);
 const run=createWasiRunner(new WebAssembly.Module(read('../dist/server/wasi/python315-metered.wasm')),zip);
 started++;
 return run(`
from io import StringIO
import pandas as pd
import numpy as np
from scipy.special import gamma
d=pd.read_csv(StringIO("k,v\\na,1\\nb,7\\na,4\\n"),engine="c")
assert pd.__version__=="3.1.0" and d.groupby("k").v.sum().to_dict()=={"a":5,"b":7}
assert int(np.dot([1,2],[3,4]))==11 and float(gamma(5))==24.
print("PASS: pandas CSV + groupby and prior NumPy/SciPy")
 `);
}
await assert.rejects(runOnce(),/missing_or_wrong_size/);
store.set(key,()=>({size:1,body:new ReadableStream()}));
await assert.rejects(runOnce(),/missing_or_wrong_size/);
assert.equal(started,0,'task ran before a valid archive was loaded');
store.set(key,()=>({size:fs.statSync(archive).size,body:Readable.toWeb(fs.createReadStream(archive,{highWaterMark:65536}))}));
const result=await runOnce();
assert.equal(result.exit_code,0,JSON.stringify(result)); assert.equal(started,1);
console.log(result.stdout.trim());
