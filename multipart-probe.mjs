// Owner-only, fixed-size capability smoke test. No user data or upload endpoint.
const l1MPSize=5*1024*1024;
const l1MPRoot='research-runner/v1/diagnostics/mp-v1/';
const l1MPMetadata=l1MPRoot+'receipt.json';
const l1MPObject=l1MPRoot+'sample.bin';
const l1MPTail=new Uint8Array([2,3,5]);
const l1MPHash='cf8f58122f0d19c0c95b3ab746fc23b5b907f5faf4f73e8da8ba229a70359b08';
const l1MPDigest=async bytes=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),n=>n.toString(16).padStart(2,'0')).join('');
export async function l1MultipartProbe(b,{action}={}){
 if(!['status','start','finish'].includes(action))return {code:'invalid_probe_action'};
 if(typeof b?.createMultipartUpload!=='function'||typeof b?.resumeMultipartUpload!=='function')
  return {code:'multipart_binding_unavailable'};
 const current=await b.get(l1MPMetadata);
 const receipt=current?await current.json():null;
 if(action==='status')return {state:receipt?.state??'not_started',received_parts:receipt?.parts??0};
 if(receipt?.state==='verified')return {state:'verified',received_parts:2,bytes:l1MPSize+3,sha256:l1MPHash};
 if(action==='start'){
  if(receipt)return {state:receipt.state,received_parts:receipt.parts};
  const lock=await b.put(l1MPMetadata,JSON.stringify({state:'starting',parts:0}),{onlyIf:new Headers({'If-None-Match':'*'})});
  if(!lock)return {code:'probe_already_started'};
  const upload=await b.createMultipartUpload(l1MPObject);
  const head=new Uint8Array(l1MPSize);head.fill(37);
  const first=await upload.uploadPart(1,head);
  await b.put(l1MPMetadata,JSON.stringify({state:'ready',parts:1,uploadId:upload.uploadId,first}));
  return {state:'ready',received_parts:1,bytes:l1MPSize};
 }
 if(receipt?.state!=='ready')return {code:'probe_not_ready'};
 if(!await b.head(l1MPObject)){
  const upload=b.resumeMultipartUpload(l1MPObject,receipt.uploadId);
  const last=await upload.uploadPart(2,l1MPTail);
  await upload.complete([receipt.first,last]);
 }
 const object=await b.get(l1MPObject,{range:{offset:0,length:l1MPSize+3}});
 if(object?.size!==l1MPSize+3)return {code:'probe_size_mismatch'};
 const data=await object.arrayBuffer();
 if(data.byteLength!==l1MPSize+3||await l1MPDigest(data)!==l1MPHash)return {code:'probe_hash_mismatch'};
 await b.put(l1MPMetadata,JSON.stringify({state:'verified',parts:2}));
 return {state:'verified',received_parts:2,bytes:data.byteLength,sha256:l1MPHash};
}
