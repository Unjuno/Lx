const HEX = /^[0-9a-f]{64}$/;
const prefix = 'research-runner/runtime-archive/v1/';
function verifySpec(p){
  if (!p || !HEX.test(p.compressed_sha256) || !HEX.test(p.zip_sha256) ||
      !Number.isSafeInteger(p.compressed_bytes) || !Number.isSafeInteger(p.zip_bytes) ||
      p.compressed_bytes < 1 || p.compressed_bytes > 24*1024*1024 ||
      p.zip_bytes < 1 || p.zip_bytes > 28*1024*1024) throw Error('invalid_pinned_archive_spec');
}
function ensureDone(length, expected, message){
  if(length!==expected) throw Error(message);
}
const digestHex = b => [...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,'0')).join('');
// R2 content is data only. Native WASM remains a deployment-time import.
export async function loadPinnedRuntimeZIP(bucket, spec, DigestStream=crypto.DigestStream) {
  verifySpec(spec);
  if(typeof DigestStream!=='function') throw Error('streaming_digest_unavailable');
  const object=await bucket.get(prefix+spec.compressed_sha256);
  if(!object?.body || object.size!==spec.compressed_bytes) throw Error('runtime_archive_missing_or_wrong_size');
  const zip=new Uint8Array(spec.zip_bytes);
  const hash=new DigestStream('SHA-256');
  // Feed only one source chunk at a time to the digest branch, then the inflater.
  const writer=hash.getWriter();
  let seen=0, offset=0, closed=false;
  const decompressed=object.body.pipeThrough(new TransformStream({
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
