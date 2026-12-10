// P0: bounded sequential real-byte transfer on the existing owner-only site.
const l1TransferMax=256*1024, l1ChunkSize=64*1024;
const l1TransferPrefix='research-runner/v2/transfers/';
const l1TransferHash=/^[0-9a-f]{64}$/;
const l1WriteOnce=new Headers({'If-None-Match':'*'});
const l1FaultFixture='531eb1b25b0fbd99f082f54dc465b04b8509afb03a48c1f7588b9ceb6051c5f1';
const l1FaultPart='ba5ee0486b4d231758b9efb783024010f727079dbc21ef493cf4b0fb268c37ff';
const l1TransferKeys={start:['request_id','bytes','sha256'], status:['upload_id'],
 append:['upload_id','offset_bytes','sha256','base64'], probe:['upload_id','offset_bytes','sha256','base64'], finish:['upload_id'],
 read:['upload_id','offset_bytes','length_bytes']};
const l1TransferField={type:'string',pattern:l1TransferHash.source};
const l1TransferNum={type:'integer',minimum:0,maximum:l1TransferMax};
const l1TransferInputs={request_id:{type:'string',pattern:'^[A-Za-z0-9_-]{1,80}$'},bytes:l1TransferNum,
 upload_id:l1TransferField,sha256:l1TransferField,offset_bytes:l1TransferNum,length_bytes:{type:'integer',minimum:1,maximum:l1ChunkSize},
 base64:{type:'string',minLength:4,maxLength:4*Math.ceil(l1ChunkSize/3)}};
export const l1TransferTools=Object.keys(l1TransferKeys).map(op=>({name:'runner_transfer_'+op,title:'runner_transfer_'+op,
 description:({start:'Start a private transfer of at most 256 KiB with a fixed expected SHA-256.',status:'Read the durable confirmed offset after a disconnect.',append:'Verify and store the next 64 KiB block or shorter final block before advancing the offset.',probe:'Owner-only P0 acceptance test. Only the fixed fixture and third chunk can be accepted. Inject a failed HTTP response after its durable commit.',finish:'Re-read the stored bytes, verify the full SHA-256, and publish an immutable dataset ID.',read:'Read a byte range from a verified completed transfer.'})[op],
 inputSchema:{type:'object',additionalProperties:false,required:l1TransferKeys[op],
  properties:Object.fromEntries(l1TransferKeys[op].map(k=>[k,l1TransferInputs[k]]))},
 annotations:{readOnlyHint:['status','read'].includes(op),openWorldHint:false,destructiveHint:false,idempotentHint:true}}));
export const l1TransferDigest=async data=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',data)),x=>x.toString(16).padStart(2,'0')).join('');
const l1TransferMeta=(id,s)=>({upload_id:id,bytes:s.bytes,sha256:s.sha256,confirmed_offset:s.offset,state:s.state,expires_at:s.expires_at,
 ...(s.state==='verified'?{dataset_id:s.sha256}:{}),...(s.fault_probe_commit?{fault_probe_commit:s.fault_probe_commit}:{}),chunks:s.parts.map(p=>({offset_bytes:p.offset,length_bytes:p.bytes,sha256:p.hash}))});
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
export async function l1TransferCall(b,name,a){
 const op=name.slice('runner_transfer_'.length), fields=l1TransferKeys[op];
 if(!fields||!a||Object.keys(a).length!==fields.length||fields.some(k=>!Object.hasOwn(a,k)))return {code:'invalid_transfer_input'};
 const ishash=x=>typeof x==='string'&&l1TransferHash.test(x);
 if(op==='start'){
  if(typeof a.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(a.request_id)||!ishash(a.sha256)||!Number.isSafeInteger(a.bytes)||a.bytes<1||a.bytes>l1TransferMax)return {code:'invalid_transfer_input'};
  const id=await l1TransferDigest(new TextEncoder().encode('l1-p0:'+a.request_id)),key=l1TransferPrefix+id+'/state';
  const initial={state:'receiving',bytes:a.bytes,sha256:a.sha256,offset:0,parts:[],expires_at:Date.now()+24*60*60*1000};
  if(await b.put(key,JSON.stringify(initial),{onlyIf:l1WriteOnce}))return l1TransferMeta(id,initial);
  const current=await b.get(key);
  if(!current)return {code:'checkpoint_unavailable'};
  const s=await current.json();
  return s.bytes===a.bytes&&s.sha256===a.sha256?l1TransferMeta(id,s):{code:'idempotency_conflict'};
 }
 if(!ishash(a.upload_id))return {code:'invalid_transfer_id'};
 const root=l1TransferPrefix+a.upload_id+'/', key=root+'state';
 const current=await b.get(key);
 if(!current)return {code:'unknown_transfer'};
 const s=await current.json(), receipt=()=>l1TransferMeta(a.upload_id,s);
 if(s.state!=='verified'&&Date.now()>=s.expires_at)return {code:'transfer_expired',confirmed_offset:s.offset};
 if(op==='status')return receipt();
 if(op==='append'||op==='probe'){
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
  await b.put(chunkKey,data,{onlyIf:l1WriteOnce});
  const next={...s,offset:s.offset+len,...(op==='probe'?{fault_probe_commit:'after_durable_commit_before_success_response'}:{}),parts:[...s.parts,{offset:s.offset,bytes:len,hash:a.sha256}]};
  return await l1TransferSet(b,key,next,current.etag)?l1TransferMeta(a.upload_id,next):{code:'checkpoint_changed',action:'query_status'};
 }
 if(op==='read'){
  if(s.state!=='verified')return {code:'transfer_unverified'};
  if(!Number.isSafeInteger(a.offset_bytes)||!Number.isSafeInteger(a.length_bytes)||a.offset_bytes<0||a.length_bytes<1||a.length_bytes>l1ChunkSize||a.offset_bytes>s.bytes-a.length_bytes)return {code:'invalid_transfer_range'};
  const data=await l1ReadBounded(await b.get(l1TransferBucketKey(s.sha256),{range:{offset:a.offset_bytes,length:a.length_bytes}}),a.length_bytes);
  return data?{dataset_id:s.sha256,offset_bytes:a.offset_bytes,length_bytes:data.length,sha256:await l1TransferDigest(data),base64:l1TransferEncode(data)}:{code:'transfer_read_mismatch'};
 }
 if(s.state==='verified')return receipt();
 if(s.offset!==s.bytes)return {code:'incomplete_transfer',confirmed_offset:s.offset};
 const full=new Uint8Array(s.bytes);let cursor=0;
 for(const p of s.parts){
  if(p.offset!==cursor||cursor+p.bytes>full.length)return {code:'transfer_manifest_mismatch'};
  const data=await l1ReadBounded(await b.get(root+'parts/'+p.offset+'/'+p.hash),p.bytes);
  if(!data||await l1TransferDigest(data)!==p.hash)return {code:'stored_chunk_mismatch'};
  full.set(data,cursor);cursor+=p.bytes;
 }
 if(cursor!==full.length||await l1TransferDigest(full)!==s.sha256)return {code:'whole_hash_mismatch'};
 await b.put(l1TransferBucketKey(s.sha256),full,{onlyIf:l1WriteOnce});
 const done={...s,state:'verified'};
 return await l1TransferSet(b,key,done,current.etag)?l1TransferMeta(a.upload_id,done):{code:'checkpoint_changed',action:'query_status'};
}
