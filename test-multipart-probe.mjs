import assert from 'node:assert/strict';
import {l1MultipartProbe} from './multipart-probe.mjs';
const objects=new Map(),parts=new Map(),calls=[];
const connect=()=>({
 get:async key=>{const v=objects.get(key);return v===undefined?null:typeof v==='string'?{json:async()=>JSON.parse(v)}:{size:v.length,arrayBuffer:async()=>v.buffer};},
 head:async key=>objects.has(key),
 put:async (key,data,opts)=>{if(opts?.onlyIf&&objects.has(key))return null;objects.set(key,data);return {};},
 createMultipartUpload:async key=>({uploadId:'persistent-001',uploadPart:async(n,data)=>{calls.push(n);parts.set(n,data);return {partNumber:n,etag:'p'+n};}}),
 resumeMultipartUpload:(key,id)=>{
  assert.equal(id,'persistent-001');
  return {uploadPart:async(n,data)=>{calls.push(n);parts.set(n,data);return {partNumber:n,etag:'p'+n};}, complete:async refs=>{
   assert.deepEqual(refs,[{partNumber:1,etag:'p1'},{partNumber:2,etag:'p2'}]);
   const result=new Uint8Array(parts.get(1).length+parts.get(2).length);
   result.set(parts.get(1));result.set(parts.get(2),parts.get(1).length);
   objects.set(key,result);
  }};
 }
});
assert.equal((await l1MultipartProbe({}, {action:'status'})).code,'multipart_binding_unavailable');
assert.equal((await l1MultipartProbe(connect(),{action:'start'})).received_parts,1);
assert.equal((await l1MultipartProbe(connect(),{action:'start'})).received_parts,1);
assert.equal((await l1MultipartProbe(connect(),{action:'status'})).received_parts,1);
assert.equal((await l1MultipartProbe(connect(),{action:'finish'})).state,'verified');
assert.equal((await l1MultipartProbe(connect(),{action:'finish'})).state,'verified');
assert.deepEqual(calls,[1,2]);
console.log('new request resumes saved R2 upload, no repeated parts, whole-object SHA-256 matches');
