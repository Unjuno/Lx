// From tracked sources only: Node 20+, Python 3 and Git. No packaged WASI or network.
// Accept optional rebuilt Worker directories for a second, candidate-specific pass.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {createHash} from 'node:crypto'
import {cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join, resolve} from 'node:path'
import {fileURLToPath, pathToFileURL} from 'node:url'
import {checkQueueHold} from '../verify_queue_hold.mjs'
import {prepare, retire} from './prepare.mjs'
import {checkRetirement} from './gate.mjs'

const digest=s=>createHash('sha256').update(s).digest('hex')
const root=fileURLToPath(new URL('../../../',import.meta.url))
const scratch=mkdtempSync(join(tmpdir(),'lx-retire-source-'))
const runner='research-runner.mjs'
const manifest='research-runner/v1/state.json'
const read=(folder,file=runner)=>readFileSync(join(folder,file),'utf8')
function copy(folder,source,dest=source){
  cpSync(join(root,source),join(folder,dest),{recursive:true})
}
function patch(folder,name,...files){
  execFileSync('git',['apply','--no-index',...files.map(f=>'--include='+f),
    join(root,'recovery',name+'.patch')],{cwd:folder})
}
function sourceStage(input, label){
  const dir=join(scratch,label), stale='dist/server/index.js'
  mkdirSync(join(input,'dist/server'),{recursive:true})
  writeFileSync(join(input,stale),'// synthetic stale entrypoint\n',{flag:'wx'})
  const before=read(input), tests=read(input,'test-runner.mjs')
  assert.throws(()=>prepare(input,join(input,'nested')),/separate, new directory/)
  prepare(input,dir)
  assert.throws(()=>prepare(input,dir),{code:'EEXIST'})
  assert.equal(read(input),before)
  assert.equal(read(input,'test-runner.mjs'),tests)
  assert.equal(read(input,stale),'// synthetic stale entrypoint\n')
  assert(!existsSync(join(dir,stale)))
  assert.notEqual(read(dir,'test-runner.mjs'),tests)
  assert.match(read(dir,'test-runner.mjs'),/Retired external worker calls rejected/)
  execFileSync(process.execPath,['--check','test-runner.mjs'],{cwd:dir})
  return dir
}
const load=path=>import(pathToFileURL(path).href)
const mock=(raw=null,guest=()=>({}))=>{
  const map=new Map(); let writes=0, starts=0, scheduled=0
  if(raw!==null)map.set(manifest,{etag:'init',body:raw})
  const bucket={
    async get(k,{range}={}){
      const v=map.get(k)
      if(!v)return null
      if(typeof v.body==='string')return {etag:v.etag,json:async()=>JSON.parse(v.body)}
      const {offset=0,length=v.size}=range??{}
      const bytes=v.body.subarray(offset,offset+length)
      return {etag:v.etag,size:bytes.length,body:new Response(bytes).body}
    },
    async head(k){const v=map.get(k);return v?{size:v.size}:null},
    async put(k,body,{onlyIf}){
      writes++
      const prev=map.get(k)
      if((onlyIf.has('If-None-Match')&&prev)||(onlyIf.has('If-Match')&&onlyIf.get('If-Match')!=='"'+prev?.etag+'"'))return null
      const item={etag:String(writes),body:typeof body==='string'?body:new Uint8Array(body),
        size:typeof body==='string'?Buffer.byteLength(body):body.byteLength}
      map.set(k,item);return item
    }
  }
  const rawState=()=>map.get(manifest)?.body
  const ctx={waitUntil(){scheduled++}}
  const call=(engine,name,args,scope)=>engine.researchCall(bucket,name,args,scope,p=>{
    starts++;return {exit_code:0,stdout:'fixture\n',stderr:'',language:p.language,...guest(p)}
  })
  return {call,ctx,rawState,counts:()=>({writes,starts,scheduled})}
}

// Derive the old shapes from the exact previous handler with a synthetic callback.
// No code extracted by the retired handler is ever executed.
async function legacy(old){
  const b=mock(), call=(name,args)=>b.call(old,name,args)
  const q=await call('runner_submit',{request_id:'old-python',language:'python',code:'print(42)'})
  assert.equal(q.dispatch,'external_python_runner')
  const select={job_id:q.job_id},queued=b.rawState()
  const claim=await call('runner_claim_python',select)
  assert.equal(claim.state,'running')
  const running=b.rawState()
  await call('runner_finish_python',{...select,lease:claim.lease,exit_code:0,stdout:'42\n',stderr:''})
  const done=b.rawState(), request={request_id:'old-python',expected_fingerprint:JSON.parse(done).requests[0].fingerprint}
  const result=await call('runner_result',select)
  assert.equal(result.result.stdout,'42\n')
  assert.equal(result.stop_observed,undefined)
  assert.equal(b.counts().starts,0)
  return {queued,running,done,request,select}
}

function gateTest(done) {
  const ledger=JSON.parse(done), j=ledger.past[0], now=Date.now()
  const build=digest('source-test-only')
  const ready={expected_build:build,admissions_paused:true,unresolved_admissions:0,
    backup_verified:true,backup_etag:'fixture',current_etag:'fixture',ledger,
    status:{schema:'lx.ops.snapshot.v1',scope:'L1',slot:'idle',active:null,build,
      captured_ms:now,retention_ms:86400000,recent:[{id:j.id.slice(0,10),state:j.state,
      submitted_ms:j.submitted_at,finished_ms:j.finished_at}]}}
  const check=patch=>checkRetirement({...ready,...patch},now)
  assert.equal(check({}),'evidence_consistent_only')
  const negatives=[{expected_build:digest('other')},{admissions_paused:false},{unresolved_admissions:1},
    {backup_verified:false},{current_etag:'changed'},{ledger:null},{ledger:{...ledger,active:undefined}},
    {ledger:{...ledger,active:{language:'python'}}},{ledger:{...ledger,active:{language:'site-wasi-python'}}},
    {ledger:{...ledger,requests:[]}},{ledger:{...ledger,past:[{...j,state:'running'}]}},
    {status:{...ready.status,active:{}}},{status:{...ready.status,slot:'unknown'}},
    {status:{...ready.status,captured_ms:now-60001}},{status:{...ready.status,recent:[]}}]
  for(const neg of negatives)assert.notEqual(check(neg),'evidence_consistent_only')
  for(const key of Object.keys(ready))assert.notEqual(check({[key]:undefined}),'evidence_consistent_only')
  return negatives.length+Object.keys(ready).length
}

async function verify(old,current,f){
  const {queued,running,done,select,request}=f
  const retired=['runner_next_python','runner_claim_python','runner_finish_python']
  const names=m=>m.researchTools.map(t=>t.name)
  for(const name of retired)assert(!names(current).includes(name))
  assert.deepEqual(names(old).filter(x=>!names(current).includes(x)).sort(),retired.sort())
  assert.deepEqual(current.researchTools.find(t=>t.name==='runner_submit').inputSchema.properties.language.enum,['numeric','l1-script'])
  const guidance=current.researchTools.find(t=>t.name==='runner_status').description
  for(const reason of ['retired_external_python','unrecognized_active_job','pinned_runtime_unavailable'])assert(guidance.includes(reason))
  assert(guidance.includes('do not start or resubmit'))
  const b=mock(done)
  const submitExternal={language:'python',request_id:'new-python',code:'print(5)'}
  assert.equal((await b.call(current,'runner_submit',submitExternal,b.ctx)).code,'invalid_input')
  for(const name of retired)assert.equal((await b.call(current,name,select,b.ctx)).code,'unknown_tool')
  for(const [name,args] of [['runner_result',select],['runner_status',select],['runner_request_receipt',request]]){
    assert.deepEqual(await b.call(current,name,args),await b.call(old,name,args),name)
  }
  assert.equal((await b.call(current,'runner_request_receipt',{...request,expected_fingerprint:digest('different')})).code,'receipt_fingerprint_mismatch')
  assert.equal((await b.call(current,'runner_submit',{request_id:request.request_id,code:'return 12;'},b.ctx)).code,'idempotency_conflict')
  assert.deepEqual(b.counts(),{writes:0,starts:0,scheduled:0})
  assert.equal(b.rawState(),done)
  const expired=mock(JSON.stringify({...JSON.parse(done),past:[]}))
  assert.equal((await expired.call(current,'runner_request_receipt',request)).state,'result_not_retained')
  assert.equal((await expired.call(current,'runner_result',select)).state,'result_not_retained')

  function change(raw,patch){
    const s=JSON.parse(raw); s.active={...s.active,...patch}; return JSON.stringify(s)
  }
  const retiredReason='retired_external_python', unknown='unrecognized_active_job'
  const holds=[[queued,retiredReason],[running,retiredReason],
    [change(running,{lease_until:0}),retiredReason],
    [change(queued,{language:undefined}),retiredReason],
    [change(queued,{language:undefined,payload:'not json'}),unknown],
    [change(queued,{language:'other',payload:JSON.stringify({language:'other',code:'return 9;'})}),unknown],
    [change(queued,{language:undefined,attempt_id:'1'.repeat(32),payload:JSON.stringify({code:'return 9;'})}),unknown]]
  for(const [raw,reason] of holds){
    const t=mock(raw)
    for(const [name,args] of [['runner_request_receipt',request],['runner_continue',select],['runner_status',select],['runner_result',select]]){
      const j=await t.call(current,name,args,t.ctx)
      assert.equal(j.job_id,select.job_id);assert.equal(j.recovery_reason,reason)
      assert.equal(j.slot_held,true);assert.equal(j.safe_to_retry,false);assert.equal(j.automatically_replayed,false)
      for(const hidden of ['lease','payload','code','result','stop_observed'])assert(!(hidden in j))
    }
    for(const name of retired)assert.equal((await t.call(current,name,select,t.ctx)).code,'unknown_tool')
    assert.equal((await t.call(current,'runner_submit',{request_id:'other',code:'return 1;'},t.ctx)).code,'busy')
    assert.equal(t.rawState(),raw)
    assert.deepEqual(t.counts(),{writes:0,starts:0,scheduled:0})
  }
  for(const [lang,tool,options,code] of [
    ['numeric','runner_submit',{language:'numeric'},'return dot(x,x);'],
    ['l1-script','runner_submit',{language:'l1-script'},'(print 6) (return 6)'],
    ['site-python','runner_submit_site_python',{},'print(42)'],
    ['site-wasi-python','runner_submit_site_wasi',{},'print(42)'],
    ['site-numpy-profile','runner_submit_site_wasi',{inputs:{profile:'numpy'}},'print(42)']
  ]){
    const args={request_id:'case-'+lang,code,...options}
    if(lang==='numeric')args.inputs={x:[1,2,3]}
    const accepted=await b.call(current,tool,args)
    assert.equal(accepted.state,'queued',lang)
    const pick={job_id:accepted.job_id}
    assert.equal((await b.call(current,'runner_continue',pick)).state,'succeeded',lang)
    const result=await b.call(current,'runner_result',pick)
    assert.equal(result.stop_observed,true)
    if(lang==='numeric')assert.equal(result.result.value,14)
    else if(lang==='l1-script')assert.deepEqual(result.result.stdout,['6'])
    else assert.equal(result.result.language,lang)
    assert.equal((await b.call(current,tool,args,b.ctx)).job_id,pick.job_id)
  }
  assert.equal(b.counts().starts,3)
  assert.equal(b.counts().scheduled,0)
  assert.deepEqual(await b.call(current,'runner_result',select),await mock(done).call(old,'runner_result',select))
  return {legacyHolds:holds.length,legacyHeldWrites:0,legacyHeldStarts:0,oldResultPreserved:true,
    removedTools:retired.length,numericAndScript:2,siteRoutesMocked:b.counts().starts}
}

// Named I/O checks the real patched runner, not the WASI engine. The mock guest
// only returns deterministic bytes; the runner does range/hash checks and storage/readback.
async function verifyNamed(current){
  assert(current.researchTools.some(t=>t.name==='runner_output_read'&&t.annotations.readOnlyHint===true))
  const input=Uint8Array.of(0,31,255,127), dataset_id=digest(input)
  const specs=[['alpha',8193],['beta',1],['gamma',2],['delta',3]]
  const outputs=specs.map(([name,n],i)=>({name,data:Uint8Array.from({length:n},(_,j)=>(i*37+j)%256)}))
  const b=mock(null,p=>{
    assert.deepEqual(p.datasetFiles,[{name:'left',data:input.slice(1,3)},{name:'right',data:input.slice(3)}])
    return {output_bytes:outputs}
  })
  const call=(tool,args)=>b.call(current,tool,args)
  assert.equal((await call('runner_dataset_put',{base64:Buffer.from(input).toString('base64'),
    expected_sha256:dataset_id})).dataset_id,dataset_id)
  const args={request_id:'named-source-fixture',code:'print(42)',inputs:{
    datasets:[['left',1,2],['right',3,1]].map(([name,offset,length])=>({name,dataset_id,offset,length,
      sha256:digest(input.slice(offset,offset+length))})),
    outputs:specs.map(([name,max_bytes])=>({name,max_bytes})),retain_result:true}}
  const q=await call('runner_submit_site_wasi',args)
  assert.equal(q.state,'queued')
  const select={job_id:q.job_id}
  assert.equal((await call('runner_continue',select)).state,'succeeded')
  const completed=b.counts(), raw=b.rawState()
  const reconnect=await call('runner_request_receipt',{request_id:args.request_id,
    expected_fingerprint:q.execution_manifest.request_fingerprint})
  const result=await call('runner_result',select)
  assert.equal(reconnect.job_id,q.job_id)
  assert.equal(reconnect.attempt_id,result.attempt_id)
  assert.equal(result.stop_observed,true)
  assert.deepEqual(result.result.binary_outputs.map(x=>x.name),specs.map(([name])=>name))
  let chunks=0
  for(const {name,data} of outputs){
    const verified=[]
    for(let offset=0;offset<data.length;offset+=8192){
      const length=Math.min(data.length-offset,8192)
      const reply=await call('runner_output_read',{...select,name,offset,length})
      assert.deepEqual([reply.job_id,reply.attempt_id,reply.name,reply.offset,reply.length,
        reply.bytes,reply.sha256,reply.dataset_id],[q.job_id,result.attempt_id,name,offset,length,
        data.length,digest(data),digest(data)])
      const bytes=Buffer.from(reply.base64,'base64')
      assert.equal(bytes.length,length)
      assert.equal(digest(bytes),reply.chunk_sha256)
      verified.push(bytes);chunks++
    }
    assert.deepEqual(Buffer.concat(verified),Buffer.from(data))
  }
  assert.equal((await call('runner_output_read',{...select,name:'alpha',offset:0,length:8193})).code,'invalid_artifact_range')
  assert.equal((await call('runner_output_read',{...select,name:'missing',offset:0,length:1})).code,'artifact_unavailable')
  assert.equal((await call('runner_submit_site_wasi',args)).job_id,q.job_id)
  assert.equal(completed.starts,1)
  assert.deepEqual(b.counts(),completed)
  assert.equal(b.rawState(),raw)
  return {namedInputs:2,namedOutputs:outputs.length,outputChunks:chunks,readbackWrites:0,reconnectStarts:0}
}

try{
  const v68=join(scratch,'v68'), named=join(scratch,'named')
  mkdirSync(v68)
  for(const base of ['numeric','l1-script','multipart-probe','transfer-session','project-bundle',
                     'test-runner','test-execution-manifest','test-start-ledger','test-terminal-receipt'])copy(v68,base+'.mjs')
  const runtime='fixtures/site-wasi/site-wasi-runtime.mjs', worker='worker.mjs'
  for(const f of [runner,'runner-diagnostics.mjs',runtime,worker])copy(v68,'recovery/v61/source/'+f,f)
  copy(v68,'recovery/v65/vendor','vendor/stablelib')
  for(const p of ['v62/receipt','v63/transfer','v64/raw','v65/index','v66/auto-index','v67/import','v68/ops'])
    patch(v68,p,runner,'runner-diagnostics.mjs','transfer-session.mjs','project-bundle.mjs','test-request-receipt.mjs',runtime,worker)
  const original=read(v68)
  assert.equal(digest(original),'a113495b8092e66e25c29bdc25d9abac9526e5e5647dfc1abe5122c540727458')
  assert.throws(()=>retire(original))
  cpSync(v68,named,{recursive:true})
  async function variant(folder,source,label){
    const build='source-test-'+label, path=join(folder,build+'.mjs')
    writeFileSync(path,'const l1BuildRuntimeDigest='+JSON.stringify(build)+';\n'+source,{flag:'wx'})
    const m=await load(path)
    return {...m,build,call:m.researchCall}
  }
  const old=await variant(v68,original,'historical'), f=await legacy(old)
  const rejected=gateTest(f.done)
  patch(v68,'library-compat/queue-hold')
  const stagedV68=sourceStage(v68,'staged-v68'), next=read(stagedV68)
  assert.throws(()=>retire(next))
  for(const name of ['execution-manifest','start-ledger','terminal-receipt','request-receipt'])
    execFileSync(process.execPath,['test-'+name+'.mjs'],{cwd:stagedV68,stdio:'inherit'})
  const a=await variant(stagedV68,next,'v68-a'), b=await variant(stagedV68,next,'v68-b')
  for(const [from,to] of [[old,a],[a,b],[b,a]])await checkQueueHold(from,to)
  console.log(JSON.stringify({scope:'source_only',variant:'v68',negativeGateCases:rejected,queueHoldDirections:3,
    runner:digest(next),...await verify(old,a,f)}))
  for(const overlay of ['resources','dataset_dependencies','general_execution','named_io','directory_dependencies','named_outputs']){
    const script=join(root,'recovery/library-compat/apply_'+overlay+'.py')
    execFileSync('python3',['-I','-S','-B',script,named])
  }
  patch(named,'library-compat/queue-hold')
  const stagedNamed=sourceStage(named,'staged-named'), namedSource=read(stagedNamed)
  const n=await variant(stagedNamed,namedSource,'named')
  for(const [from,to] of [[old,n],[a,n],[n,a]])await checkQueueHold(from,to)
  console.log(JSON.stringify({scope:'source_only',variant:'named',queueHoldDirections:3,
    runner:digest(namedSource),...await verify(old,n,f),...await verifyNamed(n)}))
  for(const arg of process.argv.slice(2)){
    const folder=resolve(arg), current=await load(join(folder,runner))
    const namedChecks=current.researchTools.some(t=>t.name==='runner_output_read')?await verifyNamed(current):{}
    console.log(JSON.stringify({scope:'local_source_mock_guest',runner:digest(read(folder)),
      ...await verify(old,current,f),...namedChecks}))
  }
}finally{rmSync(scratch,{recursive:true,force:true})}
