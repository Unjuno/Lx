// Offline only. Exercise two differently stamped Workers, not source modules.
// In-memory conditional writes; counting synthetic guest. No Sites or R2 operations.
// node verify_queue_hold.mjs HELD_A HELD_B [ADDITIONAL_SOURCE_BUILD ...]
import assert from 'node:assert/strict'
import {readFileSync,readdirSync} from 'node:fs'
import {resolve,join} from 'node:path'
import {pathToFileURL} from 'node:url'
import {createHash} from 'node:crypto'
const digest = x=>createHash("sha256").update(x).digest("hex")
async function open(folder){
  // The repository's offline verify_named_outputs.mjs ESM substitutions;
  // only the WASM import, module locations and file URLs differ under Node.
  const root=resolve(folder,'dist/server')
  const workerURL=pathToFileURL(join(root,'index.js'))
  const source=readFileSync(workerURL,'utf8')
  const build=source.match(/^const l1BuildRuntimeDigest = "([0-9a-f]{64})";/)[1]
  // Recompute rather than trusting distinct marker strings alone.
  const sha=createHash('sha256')
  function walk(prefix){
    const entries=readdirSync(join(root,prefix),{withFileTypes:true})
    for(const entry of entries.sort((a,b)=>a.name<b.name?-1:a.name>b.name?1:0)){
      const path=prefix+entry.name
      if(entry.isDirectory()){walk(path+'/');continue}
      assert(entry.isFile())
      const bytes=path==='index.js'?source.slice(source.indexOf('\n')+1):readFileSync(join(root,path))
      sha.update(JSON.stringify([path,digest(bytes)])+'\n')
    }
  }
  walk('')
  assert.equal(build,sha.digest('hex'),'stale build stamp')
  const prepared=source
    .replace('import l1FixedModule from "./l1-fixed.wasm";','const l1FixedModule=new WebAssembly.Module(Uint8Array.from('+JSON.stringify([...readFileSync(join(root,'l1-fixed.wasm'))])+'));')
    .replace('from "./vendor/stablelib/sha256.mjs";','from '+JSON.stringify(new URL('./vendor/stablelib/sha256.mjs',workerURL).href)+';')
    .replace(/import\("(\.\/[^"]+)"\)/g,(_,p)=>'import('+JSON.stringify(new URL(p,workerURL).href)+')')
  const mod=await import('data:text/javascript;base64,'+Buffer.from(prepared).toString('base64'))
  assert.equal(typeof mod.researchCall,'function')
  return {call:mod.researchCall,build}
}
function mock(){
  const m=new Map()
  let writes=0,starts=0,puts=0
  const b={
    async get(k){const o=m.get(k); if(!o)return null;return {etag:o.tag,json:async()=>JSON.parse(o.data)}},
    async put(k,v,{onlyIf}={}){puts++;const o=m.get(k)
      if(onlyIf?.has('If-None-Match')&&o||onlyIf?.has('If-Match')&&onlyIf.get('If-Match')!=='"'+o?.tag+'"')return null
      const ro={data:v,tag:String(++writes)};m.set(k,ro);return ro
    }
  }
  return {b,run:()=>{starts++;return {exit_code:0,stdout:'25\n',stderr:''}},n:()=>({writes,starts,puts}),hash:()=>digest(JSON.stringify([...m]))}
}
export async function checkQueueHold(owner,other){
  assert.notEqual(owner.build,other.build,'distinct stamped builds required')
  const {b,run,n,hash}=mock()
  const tasks=[]
  const ctx={waitUntil:p=>tasks.push(p)}
  const call=(worker,name,args,scope)=>worker.call(b,name,args,scope,run)
  const submit='runner_submit_site_wasi'
  const t={request_id:'preserve-terminal-id',code:'print(25)'}
  const q={request_id:'preserve-queued-id',code:'print(5 * 5)'}
  for(const w of [owner,other])assert.equal((await call(w,'runner_capabilities',{})).runtime_build,w.build)
  const r=await call(owner,submit,t)
  assert.equal(r.state,'queued')
  const completed={job_id:r.job_id}
  assert.equal((await call(owner,'runner_continue',completed)).state,'succeeded')
  const before=await call(owner,'runner_result',completed)
  assert.equal(before.result.stdout,'25\n')
  const pending=await call(owner,submit,q)
  assert.equal(pending.state,'queued')
  assert.equal(pending.execution_manifest.runtime_build,owner.build)
  const selected={job_id:pending.job_id}
  const receipt={request_id:q.request_id,expected_fingerprint:pending.execution_manifest.request_fingerprint}
  const state=n(),pre=hash()
  const same=await call(other,submit,t,ctx)
  assert.equal(same.job_id,r.job_id)
  assert.equal(same.attempt_id,before.attempt_id)
  assert.deepEqual(await call(other,'runner_result',completed),before)
  const held=async(name,args)=>{
    const v=await call(other,name,args,ctx)
    assert.equal(v.job_id,pending.job_id,name)
    assert.equal(v.state,'queued',name)
    assert.equal(v.recovery_reason,'pinned_runtime_unavailable',name)
    assert.equal(v.slot_held,true,name)
    assert.equal(v.safe_to_retry,false,name)
    assert.equal(v.automatically_replayed,false,name)
    for(const key of ['error','result','attempt_id','started_at','finished_at','stop_observed'])assert(!(key in v),name+': '+key)
    if(name==='runner_request_receipt'){
      assert.equal(v.request_fingerprint,receipt.expected_fingerprint)
      assert.equal(v.dispatch,'not_requested')
    }else assert.deepEqual(v.execution_manifest,pending.execution_manifest)
    if(name===submit)assert.equal(v.dispatch,'not_needed')
    assert.equal(tasks.length,0,'no background dispatch')
    assert.deepEqual(n(),state,'no attempted writes or guest starts')
    assert.equal(hash(),pre,'ledger must stay byte-for-byte identical')
  }
  await held('runner_continue',selected)
  await held('runner_request_receipt',receipt)
  await held('runner_status',selected)
  await held('runner_result',selected)
  await held(submit,q)
  await held('runner_continue',selected)
  assert.equal((await call(other,submit,{...q,code:'print(99)'},ctx)).code,'idempotency_conflict')
  assert.equal((await call(other,'runner_request_receipt',{...receipt,expected_fingerprint:'0'.repeat(64)})).code,'receipt_fingerprint_mismatch')
  const busy=await call(other,submit,{...q,request_id:'fresh-id-blocked'},ctx)
  assert.equal(busy.code,'busy')
  assert.equal(busy.active_job_id,pending.job_id)
  assert.equal(tasks.length,0)
  assert.deepEqual(n(),state)
  assert.equal(hash(),pre)
  // Return to the exact owning Worker: same job and payload, one start only.
  const done=await call(owner,'runner_continue',selected)
  assert.equal(done.state,'succeeded')
  assert.equal(done.stop_observed,true)
  assert.equal(done.job_id,pending.job_id)
  assert.deepEqual(done.execution_manifest,pending.execution_manifest)
  assert.equal(n().starts,state.starts+1)
  const terminal=await call(owner,'runner_result',selected)
  assert.equal(terminal.result.stdout,'25\n')
  const post=hash()
  for(const w of [owner,other]){
    assert.equal((await call(w,'runner_continue',selected)).attempt_id,done.attempt_id)
    assert.equal((await call(w,'runner_request_receipt',receipt)).state,'succeeded')
    assert.deepEqual(await call(w,'runner_result',selected),terminal)
  }
  assert.equal(n().starts,state.starts+1)
  assert.equal(hash(),post)
  // Matching builds keep the ordinary waitUntil path as well as explicit continue.
  const next=await call(owner,submit,{...q,request_id:'own-dispatch'},ctx)
  assert.equal(next.dispatch,'wait_until')
  assert.equal(tasks.length,1)
  await Promise.all(tasks)
  assert.equal((await call(owner,'runner_result',{job_id:next.job_id})).state,'succeeded')
  assert.equal(n().starts,state.starts+2)
  return {from:owner.build,to:other.build,heldCalls:6,heldPuts:0,
    heldSchedules:0,heldStarts:0,terminalPreserved:true,ownerContinueStarts:1,ownerWaitUntilStarts:1}
}
if(process.argv[1] && import.meta.url===pathToFileURL(resolve(process.argv[1])).href){
  try{
    const [a,b,...originals]=await Promise.all(process.argv.slice(2).map(open))
    assert(a&&b,'usage: node verify_queue_hold.mjs HELD_A HELD_B [ORIGINAL ...]')
    const report=async(from,to)=>console.log(JSON.stringify(await checkQueueHold(from,to)))
    await report(a,b)
    await report(b,a)
    for(const original of originals)for(const w of [a,b])await report(original,w)
  }catch(err){console.error(err.name,err.message?.slice(0,600));process.exitCode=1}
}
