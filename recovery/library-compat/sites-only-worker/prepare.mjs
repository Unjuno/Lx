// Offline last step on a trusted, queue-held L1 Worker. Never changes its input.
// No deployment, remote calls, execution leases, receipt rewrites or new routes.
import {createHash} from 'node:crypto'
import {cpSync, lstatSync, mkdirSync, readdirSync, readFileSync, realpathSync, writeFileSync} from 'node:fs'
import {basename, dirname, join, resolve, sep} from 'node:path'
import {pathToFileURL} from 'node:url'

const hash = text => createHash('sha256').update(text).digest('hex')
const approved = new Set([
  '019825a74b7fa36ffb77f7992aa49be7ba7a5dbeca2b163e1f2a7cc4697965cf', // queue-held v68
  'a908748182aedf1456c9a77bc8fcb929a5acf1f47b4acca4a4bc9a0160f5021c', // queue-held named outputs
])

// Only numeric and l1-script omit the language column in the historical ledger.
// Do not route an old/unknown Python payload through the numeric fallback.
const holds = String.raw`const rrHold=recovery_reason=>({recovery_reason,slot_held:true,safe_to_retry:false,automatically_replayed:false});
function rrPinnedHold(j){
 if(!j||!['queued','running'].includes(j.state))return null;
 if(j.language==='python')return rrHold('retired_external_python');
 const unknown=()=>rrHold('unrecognized_active_job');
 let p;try{p=JSON.parse(j.payload);}catch{return unknown();}
 if(!p||typeof p.code!=='string'||!p.code.trim())return unknown();
 if(p.language==='python')return rrHold('retired_external_python');
 if(p.language===undefined||p.language==='l1-script'){
  if(j.language!==undefined||j.execution_manifest)return unknown();
 }else{
  const m=j.execution_manifest;
  if(!rrIsSitePy(p.language)||p.language!==j.language||
     m?.schema!=='l1.execution/v1'||m.runtime!==p.language||
     m.request_fingerprint!==j.fingerprint)return unknown();
  if(m.runtime_build!==rrBuild())return rrHold('pinned_runtime_unavailable');
 }
 if(j.state==='queued'&&(j.attempt_id!==undefined||j.started_at!==undefined||
    j.start_committed_at!==undefined||j.lease!==undefined||j.lease_until!==undefined))return unknown();
 return null;
}`

export function retire(source) {
  if(!approved.has(hash(source)))throw Error('expected a reviewed queue-held runner; no changes')
  function replace(before, after) {
    const next=source.replace(before,()=>after)
    if(next===source)throw Error('unexpected overlay input')
    source=next
  }
  replace(', rrPythonLease=120000','')
  replace('numeric for existing expressions, l1-script for bounded scripts, or python for separately isolated CPython. Python waits for an authorized external runner, not a Sites execution.',
          'numeric for expressions or l1-script for bounded scripts. Use runner_submit_site_wasi for in-Site Python.')
  replace('If pinned_runtime_unavailable, do not retry; restore the exact build first. For other queued jobs use runner_continue with the same ID.',
          'If slot_held or recovery_reason is present (including retired_external_python, unrecognized_active_job and pinned_runtime_unavailable), do not start or resubmit. Reconcile in the owning build. Otherwise continue only a verified queued job by its original ID.')
  replace('Complete a queued short numerical job if dispatch did not finish, using the same ID. This does not create another job.',
          'Continue an eligible queued Site job by its original ID. A running job can publish only its matching terminal receipt. Never resubmit a held job. This does not create another job.')
  replace("enum:['numeric','l1-script','python']", "enum:['numeric','l1-script']")
  replace(/^\s*rrTool\('runner_next_python',[^\n]*\n rrTool\('runner_claim_python',[^\n]*\n rrTool\('runner_finish_python',[^\n]*\n/m,'')
  replace(/const rrPinnedHold=j=>[^\n]+\n [^\n]+:null;/,holds)
  replace(/ \.\.\.rrPinnedHold\(j\),\n (\.\.\.\(rrRecovery\(j\)[^\n]+)\n/,
          " ...(rrRecovery(j)?{recovery_reason:'stop_not_confirmed',slot_held:true,automatically_replayed:false}:{}),\n ...rrPinnedHold(j),\n")
  replace(" if(j.language==='python')return j.state==='queued'?'external_python_runner':'not_needed';\n",'')
  replace(" if(j.language==='python')return {job_id:id,code:'external_python_runner_required'};",
          ' if(j===state.active&&rrPinnedHold(j))return rrInfo(j);')
  replace('if(j!==cur.state.active||j.state!==\'running\'||j.attempt_id!==attempt)return rrInfo(j);',
          "if(j!==cur.state.active||j.state!=='running'||j.attempt_id!==attempt||rrPinnedHold(j))return rrInfo(j);")
  replace(/async function rrPython\(b,name,a\)\{[\s\S]+?\n\}\nconst rrBytes=/,'const rrBytes=')
  replace('export async function researchCall(b,name,a,ctx,sitePython){',
          "export async function researchCall(b,name,a,ctx,sitePython){\n if(!researchTools.some(t=>t.name===name))return {code:'unknown_tool'};\n if(name==='runner_submit'&&a?.language!==undefined&&!['numeric','l1-script'].includes(a.language))return {code:'invalid_input'};")
  replace("!['numeric','l1-script','python','site-python','site-wasi-python','site-numpy-profile'].includes(a.language)",
          "!['numeric','l1-script','site-python','site-wasi-python','site-numpy-profile'].includes(a.language)")
  replace("['python','site-python','site-wasi-python','site-numpy-profile'].includes(a.language)",
          "rrIsSitePy(a.language)")
  replace(/^  if\(name==='runner_next_python'\)[^\n]+\n/m,'')
  replace(/^  if\(name==='runner_claim_python'[^\n]+\n/m,'')
  if(/rrPython|runner_(next|claim|finish)_python|external_python_runner/.test(source))throw Error('external worker code remains')
  return source
}

function updateTest(source) {
  if(hash(source)!=='9a1dda7c3f9add5a23a849c24b6ba6ef84ff117ad4d0c181285dc6ff3d25ba8e')throw Error('unexpected original test')
  return source.slice(0,source.indexOf('const python=await invoke('))+String.raw`const before=env.PROBE_LOG.n, background=pending.length;
assert.equal((await invoke('runner_submit',{request_id:'retired',language:'python',code:'print(42)'},ctx)).code,'invalid_input');
for(const name of ['runner_claim_python','runner_next_python','runner_finish_python']){
 const req=new Request('https://l1.test/mcp',{method:'POST',body:JSON.stringify({jsonrpc:'2.0',id:2,method:'tools/call',params:{name,arguments:{}}})});
 const reply=await (await worker.fetch(req,env,ctx)).json();
 assert.equal(reply.error?.message,'Unknown tool');
}
assert.equal(env.PROBE_LOG.n,before);assert.equal(pending.length,background);
console.log('Retired external worker calls rejected; no writes or dispatch');
`
}

export function prepare(input, output) {
  const src=realpathSync(input), dst=join(realpathSync(dirname(resolve(output))),basename(resolve(output)))
  if(dst===src||dst.startsWith(src+sep))throw Error('choose a separate, new directory')
  const changes=new Map()
  for(const [file,transform] of [['research-runner.mjs',retire],['test-runner.mjs',updateTest]]){
    const path=join(src,file)
    if(!lstatSync(path).isFile())throw Error('regular input files required')
    changes.set(file,transform(readFileSync(path,'utf8')))
  }
  // Do not inherit the old Worker entrypoint. Rebuild, stamp and verify before use.
  mkdirSync(dst,{mode:0o700})
  for(const name of readdirSync(src))cpSync(join(src,name),join(dst,name),{
    recursive:true,force:false,errorOnExist:true,filter:path=>{
    const s=lstatSync(path)
    if(!s.isDirectory()&&!s.isFile())throw Error('regular files and directories only')
    const relative=path.slice(src.length+1)
    return !changes.has(relative)&&relative!==join('dist','server','index.js')&&relative!=='.git'
  }})
  for(const [name,data] of changes)writeFileSync(join(dst,name),data,{flag:'wx'})
  console.log('sites-only runner source sha256 '+hash(changes.get('research-runner.mjs'))+'; rebuild required')
}
if(process.argv[1]&&import.meta.url===pathToFileURL(resolve(process.argv[1])).href){
  if(process.argv.length!==4)throw Error('usage: node prepare.mjs TRUSTED_HELD_WORKER NEW_DIRECTORY')
  prepare(...process.argv.slice(2))
}
