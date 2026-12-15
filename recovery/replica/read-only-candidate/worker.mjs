// Offline recovery candidate. The platform owner gate and the independent
// immutable-checkpoint provider are deliberately not implemented here.
export const BASE_BUILD='321c07b20d863b7ec01777e2d6ff5f96a50f9dbea2e9ade90b1ea113d333aa9f'
const stateKey='research-runner/v1/state.json'
const hex=/^[0-9a-f]{64}$/
const prefix='research-runner/'
const projectedKeys=[
  /^v1\/workspace\.json$/,
  /^v1\/terminal\/[0-9a-f]{32}\/[0-9a-f]{32}\.json$/,
  /^v1\/archived-result\/[0-9a-f]{32}\.json$/,
  /^v1\/artifacts\/[0-9a-f]{32}\/[0-9a-f]{32}\/[0-9a-f]{64}$/,
  /^v1\/datasets\/[0-9a-f]{64}$/,
  /^v2\/transfers\/[0-9a-f]{64}\/(?:state|parts\/[0-9]{1,9}\/[0-9a-f]{64})$/,
  /^v3\/dataset-index\/[0-9a-f]{64}\.json$/,
]
const readTools=Object.freeze([
  'runner_request_receipt','runner_status','runner_result',
  'runner_artifact_read','runner_binary_read','runner_output_read',
  'runner_workspace_list','runner_workspace_read',
  'runner_transfer_status','runner_transfer_read',
])
const noWrite=()=>{throw Error('recovery route cannot schedule work')}
const headers={'cache-control':'private, no-store','x-content-type-options':'nosniff'}
const json=(b,status=200)=>Response.json(b,{status,headers})
const isObject=x=>x!==null&&typeof x==='object'&&!Array.isArray(x)
const rpc=(id,result)=>json({jsonrpc:'2.0',id,result})
const fail=(id,code,message,status=200)=>json({jsonrpc:'2.0',id,error:{code,message}},status)
const validId=x=>Number.isSafeInteger(x)||typeof x==='string'&&x.length>0&&x.length<=128
const decoder=new TextDecoder('utf-8',{fatal:true})
const digest=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),n=>n.toString(16).padStart(2,'0')).join('')
async function bounded(body,limit){
  if(!body)throw Error('missing read body')
  const chunks=[],r=body.getReader()
  let n=0
  try{
    for(;;){
      const {done,value}=await r.read()
      if(done)break
      if(!(value instanceof Uint8Array)||(n+=value.length)>limit){
        await r.cancel()
        throw RangeError('read limit')
      }
      if(value.length)chunks.push(value)
    }
  }finally{r.releaseLock()}
  const bytes=new Uint8Array(n);let offset=0
  for(const x of chunks){bytes.set(x,offset);offset+=x.length}
  return bytes
}
function permitted(key){
  return typeof key==='string'&&key.startsWith(prefix)&&projectedKeys.some(re=>re.test(key.slice(prefix.length)))
}

async function recoveryStore(openCheckpoint, expectedLedgerSha256, expectedManifestSha256){
  // Only the approved immutable checkpoint adapter is consulted. This is not
  // a trust proof for an adapter or permission to mount a live bucket.
  const opened=await openCheckpoint()
  if(!isObject(opened)||opened.scope!=='L1'||opened.ledger_sha256!==expectedLedgerSha256||
    opened.manifest_sha256!==expectedManifestSha256||
    !(opened.manifest_bytes instanceof Uint8Array)||!opened.manifest_bytes.length||
    opened.manifest_bytes.length>2*1024*1024||typeof opened.bucket?.get!=='function'||
    typeof opened.bucket?.head!=='function')throw Error('checkpoint unavailable')
  const manifestBytes=new Uint8Array(opened.manifest_bytes)
  if(await digest(manifestBytes)!==expectedManifestSha256)throw Error('manifest mismatch')
  const manifest=JSON.parse(decoder.decode(manifestBytes))
  if(!isObject(manifest)||!Array.isArray(manifest.objects))throw Error('invalid manifest')
  const rows=manifest.objects.filter(r=>Array.isArray(r)&&r[0]===stateKey)
  if(rows.length!==1||rows[0].length!==5||typeof rows[0][1]!=='string'||!rows[0][1]||
    rows[0][2]!=='application/json'||!Number.isSafeInteger(rows[0][3])||
    rows[0][3]<1||rows[0][3]>4*1024*1024||rows[0][4]!==expectedLedgerSha256)
    throw Error('manifest does not bind ledger')
  const bucket=opened.bucket, ledger=await bucket.get(stateKey)
  const raw=await bounded(ledger?.body,rows[0][3])
  if(raw.length!==rows[0][3]||raw.length!==ledger.size||await digest(raw)!==expectedLedgerSha256)
    throw Error('checkpoint mismatch')
  const state=JSON.parse(decoder.decode(raw))
  if(!isObject(state)||!Object.hasOwn(state,'active')||state.active!==null&&!isObject(state.active)||
    !Array.isArray(state.past)||!Array.isArray(state.requests))throw Error('invalid checkpoint')
  return Object.freeze({
    async get(key,options){
      if(key===stateKey){
        if(options!==undefined)throw Error('invalid checkpoint read')
        return {etag:ledger.etag,size:raw.length,json:async()=>JSON.parse(decoder.decode(raw))}
      }
      if(!permitted(key))throw Error('out of checkpoint scope')
      return await bucket.get(key,options)
    },
    async head(key){
      if(key===stateKey)return {etag:ledger.etag,size:raw.length}
      if(!permitted(key))throw Error('out of checkpoint scope')
      return await bucket.head(key)
    },
  })
}

const descriptions={
  runner_status:'Read saved job state only. No retry, resume or start is possible in recovery.',
  runner_request_receipt:'Look up a saved request by its original ID and optional fingerprint. Absence is not permission to retry.',
  runner_result:'Read a saved result and supported artifacts. Recovery never reruns a job.',
  runner_transfer_status:'Read the saved transfer receipt or offset. Transfers cannot be started, resumed or committed in recovery.',
}
export function createReadOnlyRecovery({verifiedBaseBuild, expectedLedgerSha256, expectedManifestSha256,
  backend, tools, openCheckpoint}){
  // The operator must independently verify the package; a digest string is
  // neither a provenance proof nor an owner-authentication credential.
  if(verifiedBaseBuild!==BASE_BUILD||typeof expectedLedgerSha256!=='string'||!hex.test(expectedLedgerSha256)||
    typeof expectedManifestSha256!=='string'||!hex.test(expectedManifestSha256)||typeof backend?.fetch!=='function'||
    !Array.isArray(tools)||typeof openCheckpoint!=='function')throw Error('unverified recovery inputs')
  const allowed=Object.freeze(readTools.map(name=>{
    const candidates=tools.filter(t=>t.name===name)
    if(candidates.length!==1||candidates[0].annotations?.readOnlyHint!==true)
      throw Error('unverified read tool manifest')
    return {...candidates[0],...(descriptions[name]?{description:descriptions[name]}:{})}
  }))
  return Object.freeze({async fetch(req){
    const url=new URL(req.url)
    // Reject every writer, native compute and unrecognized non-MCP route
    // before reading its body, touching checkpoint storage or doing RPC work.
    if(url.pathname!=='/mcp'||url.search)return json({error:'not_found'},404)
    if(req.method!=='POST')return json({error:'method_not_allowed'},405)
    const origin=req.headers.get('origin')
    if(origin!==null&&origin!==url.origin)return json({error:'cross_origin_forbidden'},403)
    if(req.headers.get('content-type')?.split(';',1)[0].trim().toLowerCase()!=='application/json')
      return json({error:'invalid_body'},415)
    let p
    try{p=JSON.parse(decoder.decode(await bounded(req.body,8192)))}
    catch(e){return json({error:'invalid_body'},e instanceof RangeError?413:400)}
    const id=validId(p?.id)?p.id:null
    if(!isObject(p)||p.jsonrpc!=='2.0'||typeof p.method!=='string'||
      Object.keys(p).some(k=>!['jsonrpc','id','method','params'].includes(k)))
      return fail(id,-32600,'Invalid request',400)
    if(p.method==='notifications/initialized'&&!Object.hasOwn(p,'id'))return new Response(null,{status:202,headers})
    if(id===null)return fail(id,-32600,'A request ID is required',400)
    if(p.method==='server/discover')return rpc(id,{supportedVersions:['2025-11-25','2026-07-28'],capabilities:{tools:{}}})
    if(p.method==='initialize'){
      const v=p.params?.protocolVersion
      return rpc(id,{protocolVersion:v==='2025-11-25'?v:'2026-07-28',
        capabilities:{tools:{}},serverInfo:{name:'L1 read-only recovery',version:'1.0.0'}})
    }
    if(p.method==='ping')return rpc(id,{})
    if(p.method==='tools/list')return rpc(id,{tools:allowed})
    if(p.method!=='tools/call')return fail(id,-32601,'Method not available in read-only recovery')
    const a=p.params
    if(!isObject(a)||typeof a.name!=='string')return fail(id,-32602,'Invalid tool call')
    if(!readTools.includes(a.name))return fail(id,-32602,'Tool not available in read-only recovery')
    if(Object.keys(a).some(k=>!['name','arguments'].includes(k))||
      (a.arguments!==undefined&&!isObject(a.arguments)))return fail(id,-32602,'Invalid tool call')
    try{
      const store=await recoveryStore(openCheckpoint,expectedLedgerSha256,expectedManifestSha256)
      const canonical=new Request('https://recovery-checkpoint.invalid/mcp',{method:'POST',
        headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id,method:'tools/call',
          params:{name:a.name,arguments:a.arguments??{}}})})
      // In-process invocation, not an HTTP request. There is no original
      // environment object, writable storage handle or real scheduler.
      return await backend.fetch(canonical,Object.freeze({PROBE_LOG:store}),
        Object.freeze({waitUntil:noWrite}))
    }catch{return fail(id,-32052,'Verified recovery checkpoint unavailable',503)}
  }})
}
