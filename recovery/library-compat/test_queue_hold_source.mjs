// CI: reconstruct the pinned v68 runner source only. No worker package, WASM,
// deployment, remote calls or hosted storage. Node 20+ and Git; no npm install.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {createHash} from 'node:crypto'
import {cpSync,mkdtempSync,readFileSync,rmSync,writeFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
import {checkQueueHold} from './verify_queue_hold.mjs'

const root=fileURLToPath(new URL('../../',import.meta.url))
const scratch=mkdtempSync(join(tmpdir(),'lx-queue-source-'))
const exec=(exe,...args)=>execFileSync(exe,args,{cwd:scratch,stdio:'inherit'})
const copy=(from,to=from)=>cpSync(join(root,from),join(scratch,to),{recursive:true})
const runner='research-runner.mjs'
const digest=()=>createHash('sha256').update(readFileSync(join(scratch,runner))).digest('hex')
async function variant(label){
  // Deliberately non-digest identities: synthetic builds must not look like release evidence.
  const build='source-test-'+label
  const path=join(scratch,build+'.mjs')
  const source=readFileSync(join(scratch,runner),'utf8')
  writeFileSync(path,'const l1BuildRuntimeDigest='+JSON.stringify(build)+';\n'+source,{flag:'wx'})
  const {researchCall}=await import(pathToFileURL(path).href)
  return {build,call:researchCall}
}
try{
  for(const file of ['numeric','l1-script','multipart-probe','transfer-session','project-bundle',
                     'test-execution-manifest','test-start-ledger','test-terminal-receipt'])copy(file+'.mjs')
  for(const file of [runner,'runner-diagnostics.mjs'])copy('recovery/v61/source/'+file,file)
  copy('recovery/v65/vendor','vendor/stablelib')
  const include=[runner,'runner-diagnostics.mjs','transfer-session.mjs','project-bundle.mjs',
                 'test-request-receipt.mjs'].map(name=>'--include='+name)
  for(const patch of ['v62/receipt','v63/transfer','v64/raw','v65/index','v66/auto-index','v67/import','v68/ops']){
    exec('git','apply','--no-index',...include,join(root,'recovery',patch+'.patch'))
  }
  assert.equal(digest(),'a113495b8092e66e25c29bdc25d9abac9526e5e5647dfc1abe5122c540727458',
               'not the expected v68 runner source')
  const original=await variant('original')
  exec('git','apply','--no-index','--whitespace=error',fileURLToPath(new URL('queue-hold.patch',import.meta.url)))
  for(const test of ['execution-manifest','start-ledger','terminal-receipt','request-receipt']){
    exec(process.execPath,'test-'+test+'.mjs')
  }
  const a=await variant('a'), b=await variant('b')
  for(const [from,to] of [[a,b],[b,a],[original,a]]){
    const row=await checkQueueHold(from,to)
    console.log(JSON.stringify({scope:'source_only_mock_storage_and_guest',...row}))
  }
  console.log('source only: patched runner sha256 '+digest())
}finally{
  rmSync(scratch,{recursive:true,force:true})
}
