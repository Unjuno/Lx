const PREFIX='research-runner/runtime-archive/v1/';
const privateHeaders={'cache-control':'private, no-store','x-content-type-options':'nosniff'};
function output(s,code){return Response.json({status:s},{status:code,headers:privateHeaders});}
export function createFixedArchiveSeed({origin, path, expected, owner, FixedLengthStream}) {
  if(!Number.isSafeInteger(expected.bytes)||expected.bytes<1||expected.bytes>24*1024*1024||
     !/^[0-9a-f]{64}$/.test(expected.sha256)||!Number.isFinite(expected.expires_at)||
     typeof owner!=='function'||typeof FixedLengthStream!=='function') throw Error('invalid_staging_contract');
  const key=PREFIX+expected.sha256;
  return async function seed(request,bucket){
    const u=new URL(request.url);
    if(u.origin!==origin||u.pathname!==path||u.search||request.method!=='PUT')return output('not_found',404);
    if(Date.now()>=expected.expires_at)return output('unavailable',410);
    // owner() must validate identity from the trusted hosting boundary, not a user-supplied ID.
    if(request.headers.get('origin')!==origin||!await owner(request))return output('forbidden',403);
    if(request.headers.get('content-type')!=='application/octet-stream'||!request.body)return output('invalid_body',415);
    const length=request.headers.get('content-length');
    if(length!==null && length!==String(expected.bytes))return output('wrong_length',400);
    const already=await bucket.head(key);
    if(already) return output(already.size===expected.bytes?'exists':'conflict',already.size===expected.bytes?200:409);
    let seen=0;
    const abort=new AbortController();
    const exact=new FixedLengthStream(expected.bytes);
    const pipeline=request.body.pipeThrough(new TransformStream({transform(c,w){
      if(!(c instanceof Uint8Array)||c.byteLength+seen>expected.bytes)throw Error('wrong_length');
      seen+=c.byteLength;w.enqueue(c);
    },flush(){if(seen!==expected.bytes)throw Error('wrong_length');}})).pipeTo(exact.writable,{signal:abort.signal});
    void pipeline.catch(()=>{});
    try{
      const stored=await bucket.put(key,exact.readable,{
        onlyIf:new Headers({"If-None-Match":"*"}),sha256:expected.sha256,
      });
      if(!stored){abort.abort();await Promise.allSettled([pipeline]);return output('precondition_failed',409);}
      await pipeline;
      return output('stored',201);
    }catch(e){
      abort.abort();await Promise.allSettled([pipeline]);
      return output('invalid_or_unavailable',422);
    }
  };
}
