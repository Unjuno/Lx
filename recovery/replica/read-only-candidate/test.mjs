import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {lstatSync,readdirSync,readFileSync,realpathSync} from 'node:fs'
import {join,resolve} from 'node:path'
import {checkSyntheticRestoration,checkRunnerReadback} from '../test_l1_recovery_view.mjs'
import {BASE_BUILD,createReadOnlyRecovery} from './worker.mjs'

const base='research-runner/v1/', stateKey=base+'state.json'
const sha=b=>createHash('sha256').update(b).digest('hex')
const moduleURL=s=>'data:text/javascript;base64,'+Buffer.from(s).toString('base64')
const bytes=s=>Buffer.from(s,'utf8')
const j=s=>bytes(JSON.stringify(s))
const none=()=>{unexpected++;throw Error('unexpected external I/O, guest or mutation')}
let unexpected=0
globalThis.fetch=globalThis.__lxForbidden=none
WebAssembly.instantiate=none

function loadExactPackage(folder){
  const root=resolve(folder,'dist/server'), files=[]
  assert.equal(realpathSync(root),root)
  const dirs=new Set(['vendor','vendor/stablelib','wasi','wasi/notices','wasi/shim','wasi/shim/dist'])
  function visit(dir=''){
    for(const e of readdirSync(join(root,dir),{withFileTypes:true}).sort((a,b)=>a.name<b.name?-1:a.name>b.name?1:0)){
      const p=dir+e.name
      if(e.isDirectory()){assert(dirs.has(p));visit(p+'/')}
      else{assert(e.isFile()&&files.length<104);files.push(p)}
    }
  }
  visit()
  assert.equal(files.length,104)
  assert.equal(sha(JSON.stringify(files)),'054af642a9f5bf5f26bfdec6b4c327955e8de51a4804e927a0d5a19b7b4020e0')
  const kept=new Map(), hash=createHash('sha256')
  let total=0
  for(const name of files){
    const path=join(root,name), st=lstatSync(path)
    assert(st.isFile()&&(total+=st.size)<=64*1024*1024)
    const body=readFileSync(path)
    assert.equal(body.length,st.size)
    let unstamped=body
    if(name==='index.js'){
      const marker=bytes('const l1BuildRuntimeDigest = "'+BASE_BUILD+'";\n')
      assert(body.subarray(0,marker.length).equals(marker))
      unstamped=body.subarray(marker.length)
    }
    hash.update(JSON.stringify([name,sha(unstamped)])+'\n')
    if(name==='index.js'||name==='l1-fixed.wasm'||name.startsWith('vendor/stablelib/'))kept.set(name,body)
  }
  assert.equal(hash.digest('hex'),BASE_BUILD)
  function vendor(name){
    return moduleURL(kept.get('vendor/stablelib/'+name+'.mjs').toString('utf8')
      .replace(/from "\.\/(int|binary|wipe)\.mjs"/g,(_,dep)=>'from '+JSON.stringify(vendor(dep))))
  }
  const source=kept.get('index.js').toString('utf8')
    .replace('import l1FixedModule from "./l1-fixed.wasm";','const l1FixedModule=new WebAssembly.Module(Uint8Array.from('+
      JSON.stringify([...kept.get('l1-fixed.wasm')])+'));')
    .replace('from "./vendor/stablelib/sha256.mjs";','from '+JSON.stringify(vendor('sha256'))+';')
    .replace(/import\("\.\/[^"]+"\)/g,'globalThis.__lxForbidden()')
  assert(!/\bimport\s*\(/.test(source))
  return import(moduleURL(source))
}

assert.equal(process.argv.length,3,'Provide the exact final-named offline Worker directory')
const mod=await loadExactPackage(process.argv[2])
const baseOptions={verifiedBaseBuild:BASE_BUILD,expectedLedgerSha256:'0'.repeat(64),
  expectedManifestSha256:'0'.repeat(64),backend:mod.default,tools:mod.researchTools}
const origin='https://l1-fixture.invalid'
let sequence=0
const req=(message,options={})=>new Request(origin+'/mcp',{method:'POST',headers:{'content-type':'application/json'},
  body:JSON.stringify(message),...options})
const rpcReq=(method,params)=>req({jsonrpc:'2.0',method,params,id:++sequence})
const toolReq=(name,args)=>rpcReq('tools/call',{name,arguments:args})
async function query(worker,name,args){
  const r=await worker.fetch(toolReq(name,args),{PROBE_LOG:{get:none,head:none,put:none}},{waitUntil:none})
  assert.equal(r.status,200,name)
  assert.match(r.headers.get('cache-control'),/\bno-store\b/)
  const response=await r.json()
  assert.equal(response.id,sequence)
  assert(!response.error&&!response.result.isError,name)
  const dto=response.result.structuredContent
  if(name==='runner_artifact_read')return {...dto,blob:response.result.content[0].resource.blob}
  return dto
}

let opened=0
assert.throws(()=>createReadOnlyRecovery({...baseOptions,verifiedBaseBuild:'d'.repeat(64),openCheckpoint:none}))
for(const key of ['expectedLedgerSha256','expectedManifestSha256'])
  assert.throws(()=>createReadOnlyRecovery({...baseOptions,[key]:undefined,openCheckpoint:none}))
const guarded=createReadOnlyRecovery({...baseOptions,openCheckpoint(){opened++;throw Error('not configured')}})
const counted=async(...args)=>{const r=await guarded.fetch(...args);assert.equal(opened,0);assert.equal(unexpected,0);return r}
const materialized={job_id:'1'.repeat(32)}, upload={upload_id:'2'.repeat(64)}, hash='3'.repeat(64)
const source={request_id:'fixture-no-start',code:'print(42)'}
const writers=[
  ['runner_submit',source],['runner_submit',{...source,language:'numeric',code:'return 1;'}],
  ['runner_submit',{...source,language:'l1-script',code:'(return 1)'}],
  ['runner_submit',{...source,language:'python'}],
  ['runner_submit_site_python',source],['runner_submit_site_wasi',source],
  ['runner_submit_site_wasi',{...source,inputs:{profile:'numpy',data:[1]}}],
  ['runner_submit_site_wasi',{...source,inputs:{outputs:[{name:'a',max_bytes:16}],retain_result:true}}],
  ['runner_workspace_run',{request_id:source.request_id,entry:{name:'test.py',sha256:hash}}],
  ['runner_dataset_run',{...source,dataset_id:hash,offset:0,length:1}],
  ['runner_project_run',{request_id:source.request_id,project_id:hash,entry_module:'main'}],
  ['runner_continue',materialized],['runner_workspace_put',{name:'test.py',content:source.code}],
  ['runner_dataset_put',{base64:'NDI=',expected_sha256:sha('42')}],
  ['runner_transfer_start',{request_id:source.request_id,bytes:1,sha256:hash}],
  ['runner_transfer_stream_start',{request_id:source.request_id,bytes:1,sha256:hash,key_sha256:hash}],
  ['runner_transfer_index_start',{request_id:source.request_id,bytes:9*1024*1024,sha256:hash,key_sha256:hash}],
  ['runner_transfer_append',{...upload,offset_bytes:0,sha256:sha('42'),base64:'NDI='}],
  ['runner_transfer_probe',{...upload,offset_bytes:131072,sha256:sha('42'),base64:'NDI='}],
  ['runner_transfer_finish',upload],['disconnect_probe',{probe_id:'12345678'}],
  ...['start','finish','status'].map(action=>['runner_dataset_multipart_probe',{action}]),
  ...['prepare','recover','before_launch'].map(step=>['runner_recovery_probe',{step}]),
]
const retired=['runner_next_python','runner_claim_python','runner_finish_python']
const notAllowed=['runner_probe_wasm','runner_probe_site_python','runner_probe_site_numpy',
  'run_numeric_code','benchmark_worker','disconnect_probe_status','runner_capabilities',
  'runner_submit_site_wasi ', 'unknown','constructor','__proto__']
assert.equal(new Set(writers.map(([name])=>name)).size,18)
for(const [name,args] of [...writers,...retired.map(n=>[n,materialized]),...notAllowed.map(n=>[n,{}])]){
  const r=await counted(toolReq(name,args),{PROBE_LOG:{get:none,head:none,put:none}},{waitUntil:none})
  const p=await r.json()
  assert.equal(r.status,200)
  assert.deepEqual(p.error,{code:-32602,message:'Tool not available in read-only recovery'},name)
}
let pulled=0
const body=new ReadableStream({pull(){pulled++;throw Error('raw upload body read')}},{highWaterMark:0})
const uploadReq=new Request(origin+'/api/dataset-chunk/'+upload.upload_id+'/0',{method:'PUT',body,duplex:'half'})
assert.equal((await counted(uploadReq)).status,404)
assert.equal(uploadReq.bodyUsed,false);assert.equal(pulled,0)
for(const [path,status,method] of [['/',404],['/api/benchmark',404,'POST'],['/api/lx/ops/v1/status',404],
 ['/api/lx/ops/v1/export',404],['/mcp?unknown=1',404,'POST'],['/mcp/',404],['/mcp',405],
 ['/%6dcp',404],['/mcp%2f',404]])assert.equal((await counted(new Request(origin+path,{method}))).status,status)
assert.equal((await counted(req({}, {headers:{'content-type':'text/plain'}}))).status,415)
assert.equal((await counted(req({}, {headers:{'content-type':'application/json','origin':'https://outside.invalid'}}))).status,403)
assert.equal((await counted(req('x'.repeat(8192)))).status,413)
assert.equal((await counted(req([{jsonrpc:'2.0',id:1,method:'ping'}]))).status,400)
assert.equal((await (await counted(rpcReq('tools/call',{name:'runner_result',arguments:[]}))).json()).error.code,-32602)
assert.equal((await (await counted(rpcReq('resource/anything',{}))).json()).error.code,-32601)
assert.equal((await (await counted(rpcReq('tools/list',{}))).json()).result.tools.length,10)
for(const name of ['server/discover','initialize','ping'])assert((await (await counted(rpcReq(name,{}))).json()).result)
assert.equal((await counted(req({jsonrpc:'2.0',method:'notifications/initialized'}))).status,202)

function asObject(buffer){
  const v=new Uint8Array(buffer)
  return {size:v.byteLength,etag:sha(v),body:new Response(v).body,
    json:async()=>JSON.parse(Buffer.from(v).toString('utf8')),arrayBuffer:async()=>v.slice().buffer}
}
const ledgerRow=raw=>[stateKey,'synthetic-original-version','application/json',raw.length,sha(raw)]
function mount(bucket,raw,extraRows=[]){
  const manifest_bytes=j({objects:[ledgerRow(raw),...extraRows]})
  return {scope:'L1',ledger_sha256:sha(raw),manifest_bytes,manifest_sha256:sha(manifest_bytes),bucket}
}
const pins=opened=>({expectedLedgerSha256:opened.ledger_sha256,expectedManifestSha256:opened.manifest_sha256})
async function scoped(bucket){
  const check=await bucket.get(stateKey)
  // The independent fixture below still checks its full seal on each read.
  // This projection adds an independent ledger binding to exercise this gate.
  const opened=mount(bucket,Buffer.from(await check.arrayBuffer()))
  return createReadOnlyRecovery({...baseOptions,...pins(opened),openCheckpoint:()=>opened})
}
const baseFixtures=await checkSyntheticRestoration()
const checkpoint=await checkRunnerReadback(async (bucket,name,args)=>query(await scoped(bucket),name,args),true)
assert.equal(checkpoint.reads,16)
assert.equal(checkpoint.writes,0);assert.equal(checkpoint.starts,0)

const id=n=>n.toString(16).repeat(32)
const now=Date.now(), day=86400000
const reference=(n)=>({id:id(n),request_id:'fixture-'+n,fingerprint:String(n).repeat(64),submitted_at:now-2*day})
const legacy={...reference(1),language:'python',state:'succeeded',finished_at:now-2,result:{exit_code:0,stdout:'legacy\n'}}
const active={...reference(2),language:'python',state:'running',lease_until:now-60000,payload:'{"code":"print(1)"}'}
const cold=reference(3)
function archived(n,result,details={}){
  const r=reference(n)
  return {...r,state:'succeeded',language:'site-wasi-python',attempt_id:id(n+6),stop_observed:true,finished_at:now-day-20,
    execution_manifest:{request_fingerprint:r.fingerprint,result_retention:'archived',...details},result}
}
const summary=data=>({mime_type:'application/octet-stream',bytes:data.length,sha256:sha(data),dataset_id:sha(data)})
const x=bytes('first payload'), y=bytes('second output'), z=bytes('single')
const items=[{name:'first',...summary(x)},{name:'second',...summary(y)}]
const named=archived(4,{exit_code:0,binary_outputs:items},{outputs:items.map(t=>({name:t.name,max_bytes:32}))})
const single=archived(5,{exit_code:0,binary_artifact:summary(z)},{artifact:{max_bytes:32}})
const failed={...archived(6,{exit_code:1}),state:'failed',error:'site_python_error'}
const broken=archived(7,{exit_code:0})
const ledger=j({active,past:[legacy],requests:[legacy,active,cold,named,single,failed,broken].map(o=>reference(Number(o.request_id.at(-1))))})
const archiveKey=o=>base+'archived-result/'+o.id+'.json'
const terminalKey=o=>base+'terminal/'+o.id+'/'+o.attempt_id+'.json'
const store=new Map([[stateKey,ledger],[base+'workspace.json',j({files:[{name:'proof.txt',content:'fixed',bytes:5,sha256:sha('fixed')}]})]])
for(const data of [x,y,z])store.set(base+'datasets/'+sha(data),data)
for(const o of [named,single,failed,broken]){
  store.set(archiveKey(o),j(o))
  if(o!==broken)store.set(terminalKey(o),j({job_id:o.id,attempt_id:o.attempt_id,stop_observed:true,
    finished_at:o.finished_at,outcome:{state:o.state,error:o.error,result:o.result}}))
}
let gets=0,heads=0
const bucket=Object.freeze({
  async get(key,options){
    gets++
    if(!store.has(key))return null
    const b=store.get(key), range=options?.range
    return asObject(range?b.subarray(range.offset,range.offset+range.length):b)
  },
  async head(key){heads++;return store.has(key)?{size:store.get(key).length}:null},
  put:none,delete:none,createMultipartUpload:none,
})
const initial=mount(bucket,ledger)
let selected=initial
const binding=createReadOnlyRecovery({...baseOptions,...pins(initial),openCheckpoint:()=>selected})
const read=(name,args)=>query(binding,name,args)
const known=o=>({request_id:o.request_id,expected_fingerprint:o.fingerprint})
const old=await read('runner_result',{job_id:legacy.id})
assert.equal(old.result.stdout,'legacy\n');assert.equal(old.stop_observed,undefined)
const held=await read('runner_request_receipt',known(active))
assert.equal(held.recovery_reason,'retired_external_python')
assert.equal(held.slot_held,true);assert.equal(held.safe_to_retry,false)
assert.equal(held.automatically_replayed,false);assert.equal(held.stop_observed,undefined)
assert.equal((await read('runner_status',{job_id:active.id})).recovery_reason,held.recovery_reason)
const expired=await read('runner_request_receipt',known(cold))
assert.equal(expired.state,'result_not_retained');assert.notEqual(expired.safe_to_retry,true)
assert.equal((await read('runner_request_receipt',{request_id:'absent'})).safe_to_retry,false)
assert.equal((await read('runner_request_receipt',{...known(active),expected_fingerprint:hash})).code,'receipt_fingerprint_mismatch')
assert.equal((await read('runner_result',{job_id:failed.id})).state,'failed')
const work=await read('runner_workspace_list',{})
assert.deepEqual(work.files,[{name:'proof.txt',bytes:5,sha256:sha('fixed')}])
const noReceipt=await read('runner_result',{job_id:broken.id})
assert.equal(noReceipt.code,'storage_or_runtime_error')
assert.notEqual(noReceipt.state,'result_not_retained')
for(const [name,raw] of [['first',x],['second',y]]){
  const slice=raw.subarray(1,4)
  const r=await read('runner_output_read',{job_id:named.id,name,offset:1,length:slice.length})
  assert.deepEqual([r.name,r.attempt_id,r.sha256,r.chunk_sha256,r.base64],
    [name,named.attempt_id,sha(raw),sha(slice),slice.toString('base64')])
}
assert.equal((await read('runner_output_read',{job_id:named.id,name:'missing',offset:0,length:1})).code,'artifact_unavailable')
const one=await read('runner_binary_read',{job_id:single.id,offset:0,length:z.length})
assert.equal(one.base64,z.toString('base64'));assert.equal(one.chunk_sha256,sha(z))
const original=store.get(base+'datasets/'+sha(x))
store.set(base+'datasets/'+sha(x),bytes('wrong'))
assert.equal((await read('runner_output_read',{job_id:named.id,name:'first',offset:0,length:1})).code,'artifact_integrity_mismatch')
store.set(base+'datasets/'+sha(x),original)
async function refuses(worker){
  const response=await worker.fetch(toolReq('runner_result',{job_id:legacy.id}),
    {PROBE_LOG:{get:none,head:none}},{waitUntil:none})
  assert.equal(response.status,503)
  assert.equal((await response.json()).error.code,-32052)
}
const absent={get:async()=>null,head:bucket.head}
const bucketFor=raw=>({get:async()=>{gets++;return asObject(raw)},head:bucket.head})
const malformed=j({past:[],requests:[]})
for(const [bad,expected] of [[null,initial],[{...initial,ledger_sha256:hash},initial],
  [{...initial,scope:'not-L1'},initial],[{...initial,bucket:absent},initial],
  ...[[malformed,malformed],[ledger,malformed]].map(([raw,actual])=>{
    const mountPoint=mount(bucketFor(actual),raw)
    return [mountPoint,mountPoint]
  })]){
  await refuses(createReadOnlyRecovery({...baseOptions,...pins(expected),openCheckpoint:()=>bad}))
}
const alternateLedger=j({active:null,past:[],requests:[]})
const alternate=mount(bucketFor(alternateLedger),alternateLedger)
const differentManifest=mount(bucket,ledger,[[base+'datasets/'+sha(x),
  'synthetic-different-version','application/octet-stream',x.length,sha(x)]])
for(const independent of [differentManifest,alternate]){
  const valid=createReadOnlyRecovery({...baseOptions,...pins(independent),openCheckpoint:()=>independent})
  assert.equal((await query(valid,'runner_result',{job_id:legacy.id})).code,
    independent===alternate?'unknown_job':undefined)
  const getsBeforeSwap=gets
  selected=independent
  await refuses(binding)
  selected={...initial,manifest_bytes:independent.manifest_bytes}
  await refuses(binding)
  assert.equal(gets,getsBeforeSwap,'refuse swapped manifest before reading a store object')
}
selected=initial
assert.equal((await read('runner_result',{job_id:legacy.id})).result.stdout,'legacy\n')
const duplicate=mount(bucket,ledger,[ledgerRow(ledger)])
await refuses(createReadOnlyRecovery({...baseOptions,...pins(duplicate),openCheckpoint:()=>duplicate}))
assert.equal(unexpected,0)
console.log(JSON.stringify({scope:'local_synthetic_only',base_build:BASE_BUILD,verified_files:104,
  distinct_writers_denied:18,writer_cases:writers.length,total_tool_negatives:writers.length+retired.length+notAllowed.length,
  advertised_read_tools:10,raw_body_reads:pulled,immutable_fixture:baseFixtures,recovery_roundtrip:checkpoint,
  legacy_old_result:true,cold_archive_success_and_failure:true,named_outputs:2,single_binary:true,
  swapped_checkpoint_controls:4,fixture_gets:gets,fixture_heads:heads,
  forbidden_io_or_schedule:unexpected}))
