import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {researchCall} from './research-runner.mjs';
const data=readFileSync(process.argv[2]);
const sha=x=>createHash('sha256').update(x).digest('hex');
assert.equal(sha(data),'531eb1b25b0fbd99f082f54dc465b04b8509afb03a48c1f7588b9ceb6051c5f1');
const storage=new Map();let seq=0,cut=false;
const reopen=()=>{
 const b={put:async(key,body,{onlyIf}={})=>{
  const v=storage.get(key);
  if(onlyIf.has('If-None-Match')&&v||onlyIf.has('If-Match')&&onlyIf.get('If-Match')!==('"'+v?.etag+'"'))return null;
  const x={etag:String(++seq),body};storage.set(key,x);
  if(cut&&key.endsWith('/state')&&JSON.parse(body).offset===196608){cut=false;throw Error('test response lost after durable write');}
  return x;
 },get:async(key,opts)=>{
  const v=storage.get(key);if(!v)return null;
  if(typeof v.body==='string')return {etag:v.etag,json:async()=>JSON.parse(v.body)};
  const range=opts?.range;
  const bytes=range?v.body.slice(range.offset,range.offset+range.length):v.body;
  return {body:new Response(bytes).body};
 }};
 return (op,a)=>researchCall(b,'runner_transfer_'+op,a);
};
let client=reopen();
const f={request_id:'p0-fixture',bytes:data.length,sha256:sha(data)};
const {upload_id}=await client('start',f);
assert.equal((await client('start',f)).upload_id,upload_id);
const ref={upload_id};
const parts=Array.from({length:4},(_,i)=>{
 const d=data.subarray(i*65536,(i+1)*65536);
 return {...ref,offset_bytes:i*65536,sha256:sha(d),base64:d.toString('base64')};
});
assert.equal((await client('append',parts[1])).code,'unexpected_transfer_offset');
assert.equal((await client('append',{...parts[0],sha256:'0'.repeat(64)})).code,'chunk_hash_or_length_mismatch');
assert.equal((await client('append',parts[0])).confirmed_offset,65536);
assert.equal((await client('append',parts[1])).confirmed_offset,131072);
client=reopen();
assert.equal((await client('status',ref)).confirmed_offset,131072);
cut=true;assert.equal((await client('append',parts[2])).confirmed_offset,undefined);
client=reopen();
assert.equal((await client('status',ref)).confirmed_offset,196608);
assert.equal((await client('finish',ref)).code,'incomplete_transfer');
assert.equal((await client('append',parts[3])).confirmed_offset,data.length);
assert.equal((await client('finish',ref)).dataset_id,sha(data));
const returned=[];
for(const {offset_bytes} of parts){
 const got=await client('read',{...ref,offset_bytes,length_bytes:Math.min(65536,data.length-offset_bytes)});
 returned.push(Buffer.from(got.base64,'base64'));
}
assert.deepEqual(Buffer.concat(returned),data);
console.log('P0 fixture: persisted offset, lost acknowledgement, resumed, full SHA-256 and bytes match');
