import assert from 'node:assert/strict';
import {test} from 'node:test';
import {createHash} from 'node:crypto';
import {gzipSync} from 'node:zlib';
import {readFileSync} from 'node:fs';
import {verifyRuntimeBinding} from './observe_binding.mjs';
import {loadPinnedRuntimeZIP as historical} from '../../../recovery/v58/source/fixtures/site-wasi/pinned-archive.mjs';
const loaderBytes=readFileSync(new URL('../../../recovery/v58/source/fixtures/site-wasi/pinned-archive.mjs',import.meta.url));
assert.equal(createHash('sha256').update(loaderBytes).digest('hex'),'549594a8a1d9d4feb58934e2969a3a7f417078b40a4853d25fb7880d55b40538');
const pin = bs=>({bytes:bs.length,sha256:createHash('sha256').update(bs).digest('hex')});
const stamp='a'.repeat(64);
class NativeHashStream {
  constructor(algorithm) {
    assert.equal(algorithm,'SHA-256');
    const h=createHash('sha256');
    let done,fail;
    this.digest=new Promise((resolve,reject)=>{done=resolve;fail=reject;});
    this.sink=new WritableStream({
      write(chunk){h.update(chunk);},close(){done(h.digest());},abort(e){fail(e);},
    });
  }
  getWriter(){return this.sink.getWriter();}
}
const prefix='research-runner/runtime-archive/v1/';
const zipped=Uint8Array.of(80,75,5,6,...new Uint8Array(18)); // empty ZIP EOCD
const fontsPlain=Uint8Array.of(80,75,5,6,...new Uint8Array(17),9);
const py=gzipSync(zipped);
const font=gzipSync(fontsPlain);
function archive(s,decoded,extra={}) {return {compressed_bytes:s.length,compressed_sha256:pin(s).sha256,zip_bytes:decoded.length,zip_sha256:pin(decoded).sha256,...extra};}
const part1=py.subarray(0,12), part2=py.subarray(12);
const replacement=py.subarray(py.length-4);
const oldPart2=Buffer.concat([py.subarray(12,py.length-4),Buffer.from([254,253,252])]);
const pooledParts=[part1,oldPart2];
const fonts=archive(font,fontsPlain);
const direct=archive(py,zipped,{parts:[pin(part1),pin(part2)]});
const overlay=archive(py,zipped,{parts:direct.parts,suffix_overlay:{compressed_bytes:part1.length+oldPart2.length,parts:pooledParts.map(pin),keep_bytes:py.length-4,suffix_base64:replacement.toString('base64')}});
function fixture(bytes, alter=(key,object)=>object) {
  const map=new Map(bytes.map(v=>[prefix+pin(v).sha256,v]));
  const reads=[];
  const bucket={get:async key=>{
    reads.push(key);
    const bs=map.get(key);
    if(!bs)return null;
    const body=new ReadableStream({start(ctrl){
      for(let n=0;n<bs.length;n+=5)ctrl.enqueue(bs.subarray(n,n+5));
      ctrl.close();
    }});
    return alter(key,{size:bs.length,body});
  },put(){throw Error('must not write');}, list(){throw Error('must not list');},head(){throw Error('must not head');}};
  return {reads,bucket};
}
const check=(bucket,python=direct,loader=historical,hash=NativeHashStream)=>
  verifyRuntimeBinding({bucket,runtimeBuild:stamp,python,fonts,loader,DigestStream:hash});
test('real published loader uses exactly the pinned direct reads',async()=>{
  const f=fixture([part1,part2,font]);
  const report=await check(f.bucket);
  assert.equal(report.ok,true);
  assert.equal(report.runtime_build,stamp);
  assert.deepEqual(report.parts,[{role:'python.1',...pin(part1)},{role:'python.2',...pin(part2)},{role:'fonts.1',...pin(font)}]);
  assert.deepEqual(report.completed_archives,[{role:'python',zip_sha256:pin(zipped).sha256,zip_bytes:zipped.length},{role:'fonts',zip_sha256:pin(fontsPlain).sha256,zip_bytes:fontsPlain.length}]);
  assert.deepEqual(f.reads,[part1,part2,font].map(v=>prefix+pin(v).sha256));
  assert.doesNotMatch(JSON.stringify(report),/research-runner|access_token|provider_release|bucket_name/);
});
test('same final runtime, different physical overlay inventory',async()=>{
  const f=fixture([...pooledParts,font]);
  const report=await check(f.bucket,overlay);
  assert.equal(report.ok,true);
  assert.equal(report.parts[1].sha256,pin(oldPart2).sha256);
  assert.notEqual(report.parts[1].sha256,pin(part2).sha256);
  assert.equal(report.completed_archives[0].zip_sha256,pin(zipped).sha256);
  assert.deepEqual(f.reads,[...pooledParts,font].map(v=>prefix+pin(v).sha256));
});
test('an overlay proof requires the full physical digest even for unused stored bytes',async()=>{
  const key=prefix+pin(oldPart2).sha256;
  const f=fixture([...pooledParts,font],(k,obj)=>{
    if(k!==key)return obj;
    const changed=Buffer.from(oldPart2);changed[changed.length-1]=0;
    return {size:obj.size,body:new ReadableStream({start(ctrl){ctrl.enqueue(changed);ctrl.close();}})};
  });
  let r=await check(f.bucket,overlay);
  assert.equal(r.ok,false);assert.equal(r.reason,'part_hash');
  assert.equal(f.reads.length,2);
  assert.equal(r.parts,undefined);
});
test('missing and wrong metadata stop before reading anything else',async()=>{
  let f=fixture([part2,font]);
  let r=await check(f.bucket);assert.equal(r.reason,'part_missing');assert.equal(f.reads.length,1);
  f=fixture([part1,part2,font],(key,o)=>({...o,size:o.size+1}));
  r=await check(f.bucket);assert.equal(r.reason,'part_size');assert.equal(f.reads.length,1);
});
test('short body with matching object metadata is rejected',async()=>{
  const f=fixture([part1,part2,font],(k,o)=>({size:o.size,body:new ReadableStream({start(c){c.enqueue(Uint8Array.of(1));c.close();}})}));
  const r=await check(f.bucket);assert.equal(r.reason,'part_size');assert.equal(f.reads.length,1);
});
test('unsupported arbitrary loader read or no actual read fail without storage access',async()=>{
  const f=fixture([part1,part2,font]);
  let r=await check(f.bucket,direct,ob=>ob.get('other/key'));
  assert.equal(r.reason,'read_plan_mismatch');
  r=await check(f.bucket,direct,async()=>zipped);
  assert.equal(r.reason,'read_plan_mismatch');assert.deepEqual(f.reads,[]);
});
test('missing digest primitive or invalid spec fails closed before R2',async()=>{
  const f=fixture([part1,part2,font]);
  let r=await check(f.bucket,direct,historical,123);
  assert.equal(r.reason,'digest_unavailable');
  r=await check(f.bucket,{...direct,parts:[{...pin(part1),bytes:100000000},pin(part2)]});
  assert.equal(r.reason,'invalid_spec');assert.deepEqual(f.reads,[]);
});
test('provider error returns a fixed safe code without leaking raw error',async()=>{
  const r=await check({get(){throw new Error('private storage details');}});
  assert.equal(r.reason,'storage_error');assert.doesNotMatch(JSON.stringify(r),/private/);
});
test('wrong complete archive or fonts never pass',async()=>{
  const f=fixture([part1,part2,font]);
  let r=await check(f.bucket,{...direct,zip_sha256:'f'.repeat(64)});
  assert.equal(r.reason,'archive_validation');assert.equal(f.reads.length,2);
  r=await check(fixture([part1,part2]).bucket); assert.equal(r.reason,'part_missing');
});
