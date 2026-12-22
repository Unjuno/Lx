import {SHA256 as L1IndexedSHA256} from "./vendor/stablelib/sha256.mjs";
// P0: bounded sequential real-byte transfer on the existing owner-only site.
export const l1TransferMax=1024*1024, l1ChunkSize=64*1024;
const l1RawBlock=1024*1024, l1RawMax=8*1024*1024;
const l1IndexedBlock=4*1024*1024, l1IndexedMax=256*1024*1024;
const l1DatasetIndexPrefix='research-runner/v3/dataset-index/';
const l1TransferPrefix='research-runner/v2/transfers/';
const l1TransferHash=/^[0-9a-f]{64}$/;
const l1WriteOnce=new Headers({'If-None-Match':'*'});
const l1FaultFixture='531eb1b25b0fbd99f082f54dc465b04b8509afb03a48c1f7588b9ceb6051c5f1';
const l1FaultPart='ba5ee0486b4d231758b9efb783024010f727079dbc21ef493cf4b0fb268c37ff';
const l1TransferKeys={start:['request_id','bytes','sha256'], stream_start:['request_id','bytes','sha256','key_sha256'], index_start:['request_id','bytes','sha256','key_sha256'], status:['upload_id'],
 append:['upload_id','offset_bytes','sha256','base64'], probe:['upload_id','offset_bytes','sha256','base64'], finish:['upload_id'],
 read:['upload_id','offset_bytes','length_bytes']};
const l1TransferField={type:'string',pattern:l1TransferHash.source};
const l1TransferNum={type:'integer',minimum:0,maximum:l1TransferMax};
const l1TransferInputs={request_id:{type:'string',pattern:'^[A-Za-z0-9_-]{1,80}$'},bytes:l1TransferNum, key_sha256:l1TransferField,
 upload_id:l1TransferField,sha256:l1TransferField,offset_bytes:{type:'integer',minimum:0,maximum:l1IndexedMax},length_bytes:{type:'integer',minimum:1,maximum:l1ChunkSize},
 base64:{type:'string',minLength:4,maxLength:4*Math.ceil(l1ChunkSize/3)}};
export const l1TransferTools=Object.keys(l1TransferKeys).map(op=>({name:'runner_transfer_'+op,title:'runner_transfer_'+op,
 description:({start:'Start a private segmented transfer of at most 1 MiB with a fixed expected SHA-256.',stream_start:'Start an owner-only raw-binary upload up to 64 MiB; transfers above 8 MiB use the no-copy index. Set key_sha256 to the SHA-256 of a securely random 64-character lowercase hexadecimal upload key. PUT blocks of the returned chunk_bytes (one or four MiB), or the shorter final block to /api/dataset-chunk/{upload_id}/{offset}. Requires existing Sites authorization; send X-L1-Upload-Key and X-L1-Chunk-SHA256 headers with application/octet-stream. Then use runner_transfer_finish.',index_start:'Start an owner-only indexed binary transfer up to 64 MiB, four MiB per raw PUT except a shorter last block. Use the same private upload headers and URL as stream_start. The verified whole SHA-256 advances durably with each part; finish publishes the index without reading or rewriting the whole dataset.',status:'Read the durable confirmed offset after a disconnect.',append:'Verify and store the next 64 KiB block or shorter final block before advancing the offset.',probe:'Owner-only P0 acceptance test. Only the fixed fixture and third chunk can be accepted. Inject a failed HTTP response after its durable commit.',finish:'Verify the whole SHA-256 and publish an immutable dataset ID. Indexed uploads publish only the completed part index.',read:'Read a byte range from a verified completed transfer.'})[op],
 inputSchema:{type:'object',additionalProperties:false,required:l1TransferKeys[op],
  properties:Object.fromEntries(l1TransferKeys[op].map(k=>[k,['stream_start','index_start'].includes(op)&&k==='bytes'?{type:'integer',minimum:1,maximum:l1IndexedMax}:l1TransferInputs[k]]))},
 annotations:{readOnlyHint:['status','read'].includes(op),openWorldHint:false,destructiveHint:false,idempotentHint:true}}));
export const l1TransferDigest=async data=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',data)),x=>x.toString(16).padStart(2,'0')).join('');
const l1TransferMeta=(id,s)=>({upload_id:id,bytes:s.bytes,sha256:s.sha256,confirmed_offset:s.offset,state:s.state,expires_at:s.expires_at,
 ...(s.raw?{transport:s.index?'indexed':'raw',chunk_bytes:s.index?l1IndexedBlock:l1RawBlock}:{}),...(s.state==='verified'?{dataset_id:s.sha256}:{}),...(s.fault_probe_commit?{fault_probe_commit:s.fault_probe_commit}:{}),chunks:s.parts.map(p=>({offset_bytes:p.offset,length_bytes:p.bytes,sha256:p.hash}))});
const l1TransferBucketKey=hash=>'research-runner/v1/datasets/'+hash;
const l1TransferSet=(b,key,s,tag)=>b.put(key,JSON.stringify(s),{onlyIf:new Headers({'If-Match':'"'+tag+'"'})});
function l1TransferDecode(s,length){
 if(typeof s!=='string'||s.length!==4*Math.ceil(length/3)||!/^[A-Za-z0-9+/]+={0,2}$/.test(s))return null;
 try{const v=atob(s);return v.length===length?Uint8Array.from(v,c=>c.charCodeAt(0)):null;}catch{return null;}
}
function l1TransferEncode(data){
 let s='';for(let i=0;i<data.length;i+=8192)s+=String.fromCharCode(...data.subarray(i,i+8192));return btoa(s);
}
async function l1ReadBounded(obj,length){
 if(!obj?.body)return null;
 const out=new Uint8Array(length),r=obj.body.getReader();let n=0;
 try{for(;;){const {value,done}=await r.read();if(done)break;if(n+value.length>length){await r.cancel();return null;}out.set(value,n);n+=value.length;}}
 finally{r.releaseLock();}
 return n===length?out:null;
}
async function l1TransferPutExact(b,key,data,sha256){
 const written=await b.put(key,data,{onlyIf:l1WriteOnce,sha256});
 if(written)return written.size===undefined||written.size===data.length;
 // A conditional put returning null is not a receipt for the expected bytes.
 const stored=await l1ReadBounded(await b.get(key),data.length);
 return stored!==null&&await l1TransferDigest(stored)===sha256;
}
export async function l1TransferCall(b,name,a){
 const op=name.slice('runner_transfer_'.length), fields=l1TransferKeys[op];
 if(!fields||!a||Object.keys(a).length!==fields.length||fields.some(k=>!Object.hasOwn(a,k)))return {code:'invalid_transfer_input'};
 const ishash=x=>typeof x==='string'&&l1TransferHash.test(x);
 if(op==='start'||op==='stream_start'||op==='index_start'){
  const index=op==='index_start'||(op==='stream_start'&&a.bytes>l1RawMax),raw=op!=='start';
  if(typeof a.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(a.request_id)||!ishash(a.sha256)||!Number.isSafeInteger(a.bytes)||a.bytes<1||a.bytes>(index?l1IndexedMax:raw?l1RawMax:l1TransferMax)||raw&&!ishash(a.key_sha256))return {code:'invalid_transfer_input'};
  const id=await l1TransferDigest(new TextEncoder().encode((op==='index_start'?'l1-index-v1:':raw?'l1-raw-v1:':'l1-p0:')+a.request_id)),key=l1TransferPrefix+id+'/state';
  const initial={state:'receiving',bytes:a.bytes,sha256:a.sha256,offset:0,parts:[],expires_at:Date.now()+24*60*60*1000,
   ...(raw?{raw:true,key_sha256:a.key_sha256}:{}),...(index?{index:true,sha_state:null}:{})};
  if(await b.put(key,JSON.stringify(initial),{onlyIf:l1WriteOnce}))return l1TransferMeta(id,initial);
  const current=await b.get(key);
  if(!current)return {code:'checkpoint_unavailable'};
  const s=await current.json();
  return s.bytes===a.bytes&&s.sha256===a.sha256&&s.key_sha256===a.key_sha256?l1TransferMeta(id,s):{code:'idempotency_conflict'};
 }
 if(!ishash(a.upload_id))return {code:'invalid_transfer_id'};
 const root=l1TransferPrefix+a.upload_id+'/', key=root+'state';
 const current=await b.get(key);
 if(!current)return {code:'unknown_transfer'};
 const s=await current.json(), receipt=()=>l1TransferMeta(a.upload_id,s);
 if(s.state!=='verified'&&Date.now()>=s.expires_at)return {code:'transfer_expired',confirmed_offset:s.offset};
 if(op==='status')return receipt();
 if(op==='append'||op==='probe'){
  if(s.raw)return {code:'transfer_raw_required'};
  if(op==='probe'&&(a.upload_id!==await l1TransferDigest(new TextEncoder().encode('l1-p0:p0-fault-v1-20261210'))||
   s.sha256!==l1FaultFixture||s.bytes!==196625||a.offset_bytes!==131072||a.sha256!==l1FaultPart))return {code:'probe_fixture_required'};
  if(!Number.isSafeInteger(a.offset_bytes)||a.offset_bytes<0||a.offset_bytes>=s.bytes||a.offset_bytes%l1ChunkSize||!ishash(a.sha256))return {code:'invalid_transfer_offset',confirmed_offset:s.offset};
  const len=Math.min(l1ChunkSize,s.bytes-a.offset_bytes), data=l1TransferDecode(a.base64,len);
  if(!data||await l1TransferDigest(data)!==a.sha256)return {code:'chunk_hash_or_length_mismatch',confirmed_offset:s.offset};
  if(a.offset_bytes<s.offset){
   const p=s.parts.find(p=>p.offset===a.offset_bytes);
   return p?.hash===a.sha256?{...receipt(),already_received:true}:{code:'chunk_conflict',confirmed_offset:s.offset};
  }
  if(s.state!=='receiving'||a.offset_bytes!==s.offset)return {code:'unexpected_transfer_offset',confirmed_offset:s.offset};
  const chunkKey=root+'parts/'+a.offset_bytes+'/'+a.sha256;
  if(!await l1TransferPutExact(b,chunkKey,data,a.sha256))
   return {code:'stored_chunk_mismatch',confirmed_offset:s.offset};
  const next={...s,offset:s.offset+len,...(op==='probe'?{fault_probe_commit:'after_durable_commit_before_success_response'}:{}),parts:[...s.parts,{offset:s.offset,bytes:len,hash:a.sha256}]};
  return await l1TransferSet(b,key,next,current.etag)?l1TransferMeta(a.upload_id,next):{code:'checkpoint_changed',action:'query_status'};
 }
 if(op==='read'){
  if(s.state!=='verified')return {code:'transfer_unverified'};
  if(!Number.isSafeInteger(a.offset_bytes)||!Number.isSafeInteger(a.length_bytes)||a.offset_bytes<0||a.length_bytes<1||a.length_bytes>l1ChunkSize||a.offset_bytes>s.bytes-a.length_bytes)return {code:'invalid_transfer_range'};
  const data=await l1DatasetRange(b,s.sha256,a.offset_bytes,a.length_bytes);
  return data?{dataset_id:s.sha256,offset_bytes:a.offset_bytes,length_bytes:data.length,sha256:await l1TransferDigest(data),base64:l1TransferEncode(data)}:{code:'transfer_read_mismatch'};
 }
 if(s.state==='verified')return receipt();
 if(s.offset!==s.bytes)return {code:'incomplete_transfer',confirmed_offset:s.offset};
 if(s.index)return await l1FinishIndex(b,a.upload_id,key,current,s);
 if(s.raw)return await l1FinishRaw(b,root,key,current,s,receipt);
 if(!Number.isSafeInteger(s.bytes)||s.bytes<1||s.bytes>l1TransferMax)
  return {code:'transfer_manifest_mismatch'};
 const full=new Uint8Array(s.bytes);let cursor=0;
 for(const p of s.parts){
  if(p.offset!==cursor||cursor+p.bytes>full.length)return {code:'transfer_manifest_mismatch'};
  const data=await l1ReadBounded(await b.get(root+'parts/'+p.offset+'/'+p.hash),p.bytes);
  if(!data||await l1TransferDigest(data)!==p.hash)return {code:'stored_chunk_mismatch'};
  full.set(data,cursor);cursor+=p.bytes;
 }
 if(cursor!==full.length||await l1TransferDigest(full)!==s.sha256)return {code:'whole_hash_mismatch'};
 if(!await l1TransferPutExact(b,l1TransferBucketKey(s.sha256),full,s.sha256))
  return {code:'stored_dataset_mismatch',confirmed_offset:s.offset};
 const done={...s,state:'verified'};
 return await l1TransferSet(b,key,done,current.etag)?l1TransferMeta(a.upload_id,done):{code:'checkpoint_changed',action:'query_status'};
}

function l1SecureHexEqual(a,b){
 if(typeof a!=='string'||typeof b!=='string'||a.length!==64||b.length!==64)return false;
 let diff=0;for(let i=0;i<64;i++)diff|=a.charCodeAt(i)^b.charCodeAt(i);return diff===0;
}
export async function l1TransferRawPut(b,req,id,offset){
 // The private Sites gateway remains in force; this second, per-upload key gives
 // the endpoint no write authority even if the gateway's audience changes.
 if(!b||!l1TransferHash.test(id)||!Number.isSafeInteger(offset)||offset<0)
  return {code:'invalid_transfer_input',status:400};
 if(req.headers.get('Content-Type')!=='application/octet-stream')
  return {code:'invalid_content_type',status:415};
 const secret=req.headers.get('X-L1-Upload-Key');
 const rawSha=req.headers.get('X-L1-Chunk-SHA256');
 if(!secret||!l1TransferHash.test(secret))return {code:'upload_not_authorized',status:403};
 if(!rawSha||!l1TransferHash.test(rawSha))return {code:'invalid_chunk_sha256',status:400};
 const root=l1TransferPrefix+id+'/',key=root+'state',current=await b.get(key);
 const s=current&&await current.json();
 if(!s?.raw||!l1SecureHexEqual(await l1TransferDigest(new TextEncoder().encode(secret)),s.key_sha256))
  return {code:'upload_not_authorized',status:403};
 if(Date.now()>=s.expires_at)return {code:'transfer_expired',status:410};
 const blockSize=s.index?l1IndexedBlock:l1RawBlock;
 if(offset%blockSize||offset>=s.bytes)
  return {code:'invalid_transfer_offset',status:400,confirmed_offset:s.offset};
 if(offset<s.offset){
  const part=s.parts.find(p=>p.offset===offset);
  return part?.hash===rawSha?{...l1TransferMeta(id,s),already_received:true,status:200}:
   {code:'chunk_conflict',status:409,confirmed_offset:s.offset};
 }
 if(s.state!=='receiving'||offset!==s.offset)
  return {code:'unexpected_transfer_offset',status:409,confirmed_offset:s.offset};
 const size=Math.min(blockSize,s.bytes-offset);
 const declared=req.headers.get('Content-Length');
 if(declared!==null&&declared!==String(size))
  return {code:'invalid_content_length',status:400,confirmed_offset:s.offset};
 const data=await l1ReadBounded({body:req.body},size);
 if(!data||await l1TransferDigest(data)!==rawSha)
  return {code:'chunk_hash_or_length_mismatch',status:400,confirmed_offset:s.offset};
 if(!await l1TransferPutExact(b,root+'parts/'+offset+'/'+rawSha,data,rawSha))
  return {code:'stored_chunk_mismatch',status:409,confirmed_offset:s.offset};
 const next={...s,offset:offset+size,parts:[...s.parts,{offset,bytes:size,hash:rawSha}]};
 if(s.index)next.sha_state=l1SaveIndexedState(l1RestoreIndexedState(s.sha_state,offset).update(data));
 return await l1TransferSet(b,key,next,current.etag)?{...l1TransferMeta(id,next),status:200}:
  {code:'checkpoint_changed',status:409,action:'query_status'};
};
async function l1VerifyRawObject(b,key,length,sha){
 const obj=await b.get(key);
 if(!obj?.body||obj.size!==length)return false;
 const digest=new crypto.DigestStream('SHA-256');
 try{
  await obj.body.pipeTo(digest);
  const hex=Array.from(new Uint8Array(await digest.digest),n=>n.toString(16).padStart(2,'0')).join('');
  return hex===sha;
 }catch{return false;}
}
async function l1FinishRaw(b,root,key,current,s,receipt){
 if(!Number.isSafeInteger(s.bytes)||s.bytes<1||s.bytes>l1RawMax||!l1TransferHash.test(s.sha256))
  return {code:'transfer_manifest_mismatch'};
 let offset=0;
 for(const p of s.parts){
  const n=Math.min(l1RawBlock,s.bytes-offset);
  if(n<=0||p.offset!==offset||p.bytes!==n||!l1TransferHash.test(p.hash))
   return {code:'transfer_manifest_mismatch'};
  offset+=n;
 }
 if(offset!==s.bytes)return {code:'transfer_manifest_mismatch'};
 const target=l1TransferBucketKey(s.sha256);
 if(await b.head(target)){
  if(!await l1VerifyRawObject(b,target,s.bytes,s.sha256))return {code:'stored_dataset_mismatch'};
 }else{
  const stream=new FixedLengthStream(s.bytes),writer=stream.writable.getWriter();
  const produce=(async()=>{
   try{
    for(const p of s.parts){
     const block=await l1ReadBounded(await b.get(root+'parts/'+p.offset+'/'+p.hash),p.bytes);
     if(!block||await l1TransferDigest(block)!==p.hash)throw Error('stored_chunk_mismatch');
     await writer.write(block);
    }
    await writer.close();
   }catch(error){await writer.abort(error).catch(()=>{});throw error;}
  })();
  const save=(async()=>{
   try{
    const object=await b.put(target,stream.readable,{onlyIf:l1WriteOnce,sha256:s.sha256});
    if(!object)await writer.abort().catch(()=>{});
    return object;
   }catch(error){await writer.abort(error).catch(()=>{});throw error;}
  })();
  const [sent,stored]=await Promise.allSettled([produce,save]);
  if(stored.status!=='fulfilled')
   return {code:sent.status==='rejected'&&sent.reason?.message==='stored_chunk_mismatch'?'stored_chunk_mismatch':'stream_commit_failed'};
  if(!stored.value){
   if(!await l1VerifyRawObject(b,target,s.bytes,s.sha256))return {code:'stored_dataset_mismatch'};
  }else if(sent.status!=='fulfilled'||stored.value.size!==s.bytes)return {code:'stream_commit_failed'};
 }
 const done={...s,state:'verified'};
 return await l1TransferSet(b,key,done,current.etag)?
  {...receipt(),state:'verified',dataset_id:s.sha256}:{code:'checkpoint_changed',action:'query_status'};
}

const l1DatasetIndexKey=id=>l1DatasetIndexPrefix+id+'.json';
function l1SaveIndexedState(hash){
 const s=hash.saveState();
 return {v:1,state:Array.from(s.state),buffer:s.buffer?Array.from(s.buffer.subarray(0,s.bufferLength)):[],
  bytes:s.bytesHashed};
}
function l1RestoreIndexedState(state,offset){
 const hash=new L1IndexedSHA256();
 if(offset===0&&state===null)return hash;
 const b=state?.buffer;
 if(state?.v!==1||state.bytes!==offset||!Array.isArray(state.state)||state.state.length!==8||
    state.state.some(x=>!Number.isInteger(x)||x!==(x|0))||!Array.isArray(b)||b.length!==offset%64||
    b.some(x=>!Number.isInteger(x)||x<0||x>255))throw Error('sha_checkpoint_mismatch');
 return hash.restoreState({state:Int32Array.from(state.state),buffer:Uint8Array.from(b),
  bytesHashed:offset,bufferLength:b.length});
}
function l1IndexValid(m,id){
 if(m?.schema!=='l1-dataset-index/v1'||m.sha256!==id||!l1TransferHash.test(m.upload_id)||
    !Number.isSafeInteger(m.bytes)||m.bytes<1||m.bytes>l1IndexedMax||m.block_bytes!==l1IndexedBlock||
    !Array.isArray(m.parts)||m.parts.length!==Math.ceil(m.bytes/m.block_bytes))return false;
 return m.parts.every((p,i)=>p.offset===i*m.block_bytes&&p.bytes===Math.min(m.block_bytes,m.bytes-p.offset)&&l1TransferHash.test(p.hash));
}
async function l1FinishIndex(b,id,key,current,s){
 const digest=Array.from(l1RestoreIndexedState(s.sha_state,s.offset).digest(),n=>n.toString(16).padStart(2,'0')).join('');
 if(digest!==s.sha256)return {code:'whole_hash_mismatch'};
 const m={schema:'l1-dataset-index/v1',upload_id:id,sha256:s.sha256,bytes:s.bytes,block_bytes:l1IndexedBlock,parts:s.parts};
 if(!l1IndexValid(m,s.sha256))return {code:'transfer_manifest_mismatch'};
 const mk=l1DatasetIndexKey(m.sha256);
 if(!await b.put(mk,JSON.stringify(m),{onlyIf:l1WriteOnce})){
  const old=await b.get(mk),index=old&&await old.json();
  if(!l1IndexValid(index,m.sha256)||index.bytes!==m.bytes)return {code:'stored_dataset_mismatch'};
 }
 const done={...s,state:'verified'};
 return await l1TransferSet(b,key,done,current.etag)?l1TransferMeta(id,done):
  {code:'checkpoint_changed',action:'query_status'};
}
async function l1GetIndex(b,id){
 const obj=await b.get(l1DatasetIndexKey(id));if(!obj)return null;
 const m=await obj.json();return l1IndexValid(m,id)?m:null;
}
export async function l1DatasetSize(b,id){
 const m=await l1GetIndex(b,id);if(m)return m.bytes;
 const stored=await b.head(l1TransferBucketKey(id));return stored?.size??null;
}
export async function l1DatasetRange(b,id,offset,length){
 const m=await l1GetIndex(b,id);
 if(!m){
  const o=await b.get(l1TransferBucketKey(id),{range:{offset,length}});
  if(o?.range&&(o.range.offset!==offset||o.range.length!==length))return null;
  return l1ReadBounded(o,length);
 }
 if(offset>m.bytes-length)return null;
 const result=new Uint8Array(length);let position=offset;
 for(let i=0;i<length;){
  const p=m.parts[Math.floor(position/m.block_bytes)],relative=position-p.offset;
  const take=Math.min(length-i,p.bytes-relative);
  const o=await b.get(l1TransferPrefix+m.upload_id+'/parts/'+p.offset+'/'+p.hash,
                      {range:{offset:relative,length:take}});
  if(o?.range&&(o.range.offset!==relative||o.range.length!==take))return null;
  const bytes=await l1ReadBounded(o,take);
  if(!bytes)return null;
  result.set(bytes,i);position+=take;i+=take;
 }
 return result;
}
