const HEX = /^[0-9a-f]{64}$/;
const prefix = 'research-runner/runtime-archive/v1/';
function verifySpec(p){
  if (!p || !HEX.test(p.compressed_sha256) || !HEX.test(p.zip_sha256) ||
      !Number.isSafeInteger(p.compressed_bytes) || !Number.isSafeInteger(p.zip_bytes) ||
      p.compressed_bytes < 1 || p.compressed_bytes > (p.parts?32:24)*1024*1024 ||
      p.zip_bytes < 1 || p.zip_bytes > (p.parts?32:28)*1024*1024) throw Error('invalid_pinned_archive_spec');
}
function sourceParts(p){
  if(p.parts===undefined)return [{sha256:p.compressed_sha256,bytes:p.compressed_bytes}];
  if(!Array.isArray(p.parts)||p.parts.length!==2||p.parts.some(x=>!x||!HEX.test(x.sha256)||
    !Number.isSafeInteger(x.bytes)||x.bytes<1||x.bytes>24*1024*1024)||
    p.parts.reduce((m,x)=>m+x.bytes,0)!==p.compressed_bytes)throw Error('invalid_pinned_archive_spec');
  return p.parts;
}
function streamParts(bucket,parts){
  let index=0, reader, remaining=0;
  return new ReadableStream({
    async pull(out){
      try{
       for(;;){
        if(!reader){
          if(index===parts.length){out.close();return;}
          const spec=parts[index++];
          const object=await bucket.get(prefix+spec.sha256);
          if(!object?.body)throw Error('runtime_part_missing');
          if(object.size!==spec.bytes){await object.body.cancel();throw Error('runtime_part_size_mismatch');}
          reader=object.body.getReader(); remaining=spec.bytes;
        }
        const item=await reader.read();
        if(item.done){
          reader.releaseLock();reader=undefined;
          if(remaining!==0)throw Error('runtime_part_size_mismatch');
          continue;
        }
        if(!(item.value instanceof Uint8Array)||item.value.byteLength>remaining)throw Error('runtime_part_size_mismatch');
        remaining-=item.value.byteLength;
        out.enqueue(item.value);return;
       }
      }catch(e){
        if(reader){await reader.cancel().catch(()=>{});reader.releaseLock();reader=undefined;}
        throw e;
      }
    },
    async cancel(){if(reader){await reader.cancel().catch(()=>{});reader.releaseLock();reader=undefined;}},
  },{highWaterMark:0});
}
// Reuse immutable stored parts, replacing only a bounded compressed suffix.
// Only a build-time fixture can choose the old parts, prefix length or suffix.
function streamWithPinnedSuffix(bucket,spec){
  const o=spec.suffix_overlay;
  if(o===undefined)return streamParts(bucket,sourceParts(spec));
  const limit=256*1024;
  if(!o||!spec.parts||!Array.isArray(o.parts)||!Number.isSafeInteger(o.compressed_bytes)||
    o.compressed_bytes<1||o.compressed_bytes>32*1024*1024||
    !Number.isSafeInteger(o.keep_bytes)||o.keep_bytes<1||o.keep_bytes>o.compressed_bytes||
    typeof o.suffix_base64!=='string'||o.suffix_base64.length>4*Math.ceil(limit/3))
    throw Error('invalid_runtime_suffix');
  let suffix;
  try{suffix=Uint8Array.from(atob(o.suffix_base64),c=>c.charCodeAt(0));}
  catch{throw Error('invalid_runtime_suffix');}
  if(!suffix.length||suffix.length>limit||o.keep_bytes+suffix.length!==spec.compressed_bytes)
    throw Error('invalid_runtime_suffix');
  let remain=o.keep_bytes;
  return streamParts(bucket,sourceParts(o)).pipeThrough(new TransformStream({
    transform(chunk,out){
      const take=Math.min(remain,chunk.length);
      if(take)out.enqueue(chunk.subarray(0,take));
      remain-=take;
    },
    flush(out){
      if(remain)throw Error('runtime_prefix_short');
      out.enqueue(suffix);
    },
  }));
}
function ensureDone(length, expected, message){
  if(length!==expected) throw Error(message);
}
const digestHex = b => [...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,'0')).join('');
// R2 content is data only. Native WASM remains a deployment-time import.
export async function loadPinnedRuntimeZIP(bucket, spec, DigestStream=crypto.DigestStream) {
  verifySpec(spec);
  if(typeof DigestStream!=='function') throw Error('streaming_digest_unavailable');
  const body=streamWithPinnedSuffix(bucket,spec);
  const zip=new Uint8Array(spec.zip_bytes);
  const hash=new DigestStream('SHA-256');
  void hash.digest.catch(()=>{});
  // Feed only one source chunk at a time to the digest branch, then the inflater.
  const writer=hash.getWriter();
  let seen=0, offset=0, closed=false;
  const decompressed=body.pipeThrough(new TransformStream({
    async transform(chunk,controller) {
      if(!(chunk instanceof Uint8Array)) throw Error('invalid_runtime_chunk');
      seen+=chunk.byteLength;
      if(seen>spec.compressed_bytes) throw Error('runtime_archive_too_large');
      await writer.write(chunk);
      controller.enqueue(chunk);
    },
    async flush() {
      ensureDone(seen,spec.compressed_bytes,'runtime_archive_wrong_size');
      await writer.close(); closed=true;
    },
  })).pipeThrough(new DecompressionStream('gzip'));
  const reader=decompressed.getReader();
  const abort=()=>Promise.allSettled([reader.cancel(),writer.abort()]);
  try {
    for (;;) {
      const item=await reader.read();
      if(item.done)break;
      if(offset+item.value.length>zip.length) throw Error('runtime_zip_too_large');
      zip.set(item.value,offset); offset+=item.value.length;
    }
    ensureDone(offset,zip.length,'runtime_zip_wrong_size');
    if(digestHex(await hash.digest)!==spec.compressed_sha256) throw Error('runtime_archive_wrong_hash');
    if(digestHex(await crypto.subtle.digest('SHA-256',zip))!==spec.zip_sha256) throw Error('runtime_zip_wrong_hash');
    return zip;
  } catch(e) {
    void hash.digest.catch(()=>{});
    if(!closed)await abort(); else await Promise.allSettled([reader.cancel()]);
    throw e;
  } finally {
    reader.releaseLock(); writer.releaseLock();
  }
}
