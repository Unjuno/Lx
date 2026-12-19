// Standalone candidate. Call only after the existing owner gate, with a release's
// compiled specs and exact loader. No HTTP, job operations, writes, or R2 listing here.
const HEX64=/^[0-9a-f]{64}$/;
const PREFIX='research-runner/runtime-archive/v1/'; // Must match the exact loader under test.
const MiB=1024*1024;
const validHash=x=>typeof x==='string'&&HEX64.test(x);
const within=(n,cap)=>Number.isSafeInteger(n)&&n>0&&n<=cap;
const hex=bytes=>Array.from(new Uint8Array(bytes),b=>b.toString(16).padStart(2,'0')).join('');
const badSpec=()=>{throw new Error('invalid_spec');};
function verifyArchiveSpec(a){
  if(!a||!validHash(a.zip_sha256)||!validHash(a.compressed_sha256)||
     !within(a.compressed_bytes,32*MiB)||!within(a.zip_bytes,32*MiB))badSpec();
}
function actualParts(role,spec){
  verifyArchiveSpec(spec);
  if(role==='fonts'&&(spec.parts!==undefined||spec.suffix_overlay!==undefined))badSpec();
  const source=spec.suffix_overlay===undefined?spec:spec.suffix_overlay;
  if(!source||!within(source.compressed_bytes,32*MiB))badSpec();
  const parts=(role==='python')?source.parts:[{sha256:spec.compressed_sha256,bytes:spec.compressed_bytes}];
  if(!Array.isArray(parts)||parts.length!==(role==='python'?2:1)||
      parts.some(p=>!p||!validHash(p.sha256)||!within(p.bytes,24*MiB))||
      parts.reduce((x,p)=>x+p.bytes,0)!==source.compressed_bytes)badSpec();
  return parts.map((p,i)=>Object.freeze({role:role+'.'+(i+1),sha256:p.sha256,bytes:p.bytes}));
}
export async function verifyRuntimeBinding({bucket,runtimeBuild,python,fonts,loader,DigestStream}){
  let failure=null;
  const reject=reason=>{failure??=reason;throw new Error(failure);};
  const notReady=reason=>({ok:false,runtime_build:validHash(runtimeBuild)?runtimeBuild:null,reason});
  let phases;
  try{
    if(!validHash(runtimeBuild))badSpec();
    phases=[['python',python],['fonts',fonts]].map(([role,spec])=>({role,spec,parts:actualParts(role,spec)}));
    if(phases.flatMap(x=>x.parts).reduce((n,p)=>n+p.bytes,0)>40*MiB)badSpec();
  }catch{return notReady('invalid_spec');}
  if(typeof DigestStream!=='function')return notReady('digest_unavailable');
  if(!bucket||typeof bucket.get!=='function')return notReady('storage_unavailable');
  if(typeof loader!=='function')return notReady('loader_unavailable');
  const verified=[],decoded=[];
  try{
    for(const {role,spec,parts} of phases){
      const seenParts=[];
      const active=[];
      const stop=new AbortController();
      let cursor=0;
      const view=Object.freeze({async get(key){
        if(failure)reject(failure);
        const pin=parts[cursor];
        if(!pin||key!==PREFIX+pin.sha256)reject('read_plan_mismatch');
        cursor++;
        let object;
        try{object=await bucket.get(key);}catch{reject('storage_error');}
        if(!object||!object.body)reject('part_missing');
        if(typeof object.body.pipeThrough!=='function')reject('storage_error');
        const cancel=()=>Promise.resolve().then(()=>object.body.cancel()).catch(()=>{});
        if(object.size!==pin.bytes){await cancel();reject('part_size');}
        let h,writer;
        try{
          h=new DigestStream('SHA-256');
          void h.digest.catch(()=>{});
          writer=h.getWriter();
        }catch{await cancel();reject('digest_unavailable');}
        active.push(writer);
        let bytes=0;
        const body=object.body.pipeThrough(new TransformStream({
          async transform(chunk,out){
            if(!(chunk instanceof Uint8Array))reject('storage_error');
            bytes+=chunk.byteLength;
            if(bytes>pin.bytes)reject('part_size');
            await writer.write(chunk);
            out.enqueue(chunk);
          },
          async flush(){
            if(bytes!==pin.bytes)reject('part_size');
            await writer.close();
            const sha256=hex(await h.digest);
            if(sha256!==pin.sha256)reject('part_hash');
            seenParts.push({role:pin.role,bytes,sha256});
          },
        }),{signal:stop.signal});
        return {size:object.size,body};
      }});
      try{
        const bytes=await loader(view,spec,DigestStream);
        if(cursor!==parts.length||seenParts.length!==parts.length||
           seenParts.some((p,i)=>p.role!==parts[i].role))reject('read_plan_mismatch');
        // The exact loader already verified the complete gzip and decoded ZIP SHA.
        if(!(bytes instanceof Uint8Array)||bytes.byteLength!==spec.zip_bytes)reject('archive_validation');
        verified.push(...seenParts);
        decoded.push({role,zip_bytes:bytes.byteLength,zip_sha256:spec.zip_sha256});
      }finally{
        stop.abort();
        await Promise.allSettled(active.map(async writer=>{try{await writer.abort();}finally{writer.releaseLock();}}));
      }
    }
  }catch{return notReady(failure||'archive_validation');}
  return {ok:true,runtime_build:runtimeBuild,parts:verified,completed_archives:decoded};
}
