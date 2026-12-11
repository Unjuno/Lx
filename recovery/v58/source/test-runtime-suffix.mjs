import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {gzipSync} from 'node:zlib';
import {loadPinnedRuntimeZIP} from './fixtures/site-wasi/pinned-archive.mjs';
const sha=b=>createHash('sha256').update(b).digest('hex');
class Digest extends WritableStream{
 constructor(){const h=createHash('sha256');let resolve,reject;const digest=new Promise((a,b)=>{resolve=a;reject=b});super({write(c){h.update(c)},close(){resolve(h.digest())},abort(e){reject(e)}});this.digest=digest;}
}
const plain=Buffer.from('correct artifact'), exact=gzipSync(plain), prior=Buffer.concat([exact.subarray(0,14),Buffer.from('old tail')]);
const chunk=7, src=[prior.subarray(0,chunk),prior.subarray(chunk)], pin=x=>({sha256:sha(x),bytes:x.length});
const spec={compressed_bytes:exact.length, compressed_sha256:sha(exact), zip_bytes:plain.length,zip_sha256:sha(plain),parts:[pin(exact.subarray(0,chunk)),pin(exact.subarray(chunk))],
 suffix_overlay:{compressed_bytes:prior.length,parts:src.map(pin),keep_bytes:14,suffix_base64:exact.subarray(14).toString('base64')}};
const bucket=(bins)=>({async get(key){
 const i=src.findIndex(x=>key.endsWith(sha(x))); if(i<0)return null;
 const data=bins[i]; return {size:src[i].length,body:new ReadableStream({start(c){for(let j=0;j<data.length;j+=3)c.enqueue(new Uint8Array(data.subarray(j,j+3)));c.close()}})};
}});
assert.deepEqual(Buffer.from(await loadPinnedRuntimeZIP(bucket(src),spec,Digest)),plain);
await assert.rejects(loadPinnedRuntimeZIP(bucket([src[0],src[1].subarray(0,-1)]),spec,Digest),/runtime_part_size_mismatch/);
const bad=structuredClone(spec); bad.zip_sha256='0'.repeat(64);
await assert.rejects(loadPinnedRuntimeZIP(bucket(src),bad,Digest),/runtime_zip_wrong_hash/);
const impossible=structuredClone(spec); impossible.suffix_overlay.keep_bytes++;
await assert.rejects(loadPinnedRuntimeZIP(bucket(src),impossible,Digest),/invalid_runtime_suffix/);
console.log('bounded runtime suffix, chunk crossing and fail-closed errors passed');
