import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { gunzipSync } from 'node:zlib';
import { spawnSync } from 'node:child_process';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { join, resolve, dirname } from 'node:path';
import { performance } from 'node:perf_hooks';

const fixtures=dirname(fileURLToPath(import.meta.url));
const sha=x=>createHash('sha256').update(x).digest('hex');
function py(file,input){
 const r=spawnSync('python3',['-IB',join(fixtures,file)],{input,encoding:'utf8',maxBuffer:4*1024*1024});
 if(r.status!==0)throw Error(r.stderr??'host verifier unavailable');
 return JSON.parse(r.stdout);
}
const [mode,sourceArg,distArg,journal]=process.argv.slice(2);
if(!mode||mode==='--verify-saved'){
 const saved=JSON.parse(readFileSync(join(fixtures,'wasi-terminal.json')));
 const before=JSON.parse(readFileSync(join(fixtures,'upstream-wasi-failure.json')));
 assert.equal(before.state,'failed'); assert.equal(before.stop_observed,true);
 assert.equal(before.result.exit_code,1);assert.notEqual(before.job_id,saved.job_id);
 assert.equal(sha(saved.output),saved.stdout_sha256);
 assert.deepEqual(py('verify_stdout.py',saved.output),saved.independent);
 assert.equal(saved.job_id,saved.receipt.job_id);
 assert.equal(saved.attempt_id,saved.receipt.attempt_id);
 assert.equal(saved.execution_manifest.request_fingerprint,saved.receipt.request_fingerprint);
 assert.equal(saved.receipt.stop_observed,true);
 assert.equal(saved.receipt.dispatch,'not_requested');
 assert.equal(saved.readonly_after_simulated_expiry_same,true);
 assert.deepEqual([saved.callback_count,saved.claim_count,saved.terminal_writes,saved.archives,saved.instances],[1,1,1,1,1]);
 console.log(JSON.stringify({source:'saved receipt only',case:'optuna',certificate:saved.independent,
  prior_unmodified_stopped:true,guests_started:0}));
 process.exit(0);
}
if(mode!=='--run'||!sourceArg||!distArg||!journal||process.argv.length!==6)
 throw Error('usage: run_offline.mjs --verify-saved | --run VERIFIED_SITE_SOURCE VERIFIED_DIST_WASI FRESH_JOURNAL_PREFIX');
const source=resolve(sourceArg),dist=resolve(distArg),startedPath=resolve(journal+'.started.json'),terminalPath=resolve(journal+'.terminal.json');
assert.equal(existsSync(terminalPath),false,'terminal already seen; read without replay');
const input=py('prepare_scoped.py');
const options={fuel:650000000,retain_result:true,directory_dependency_id:input.directory.sha256,
 dependency_ids:input.dependency_zips.map(d=>d.sha256)};
const expectedDir='1fe169411aa5531818bca771478939b0869bf4d5ebc19a7cda55cdc4c9f18e35';
const expectedDeps=['83fa7bf6ae60355317f6238b7e01950c556994f973b3e6aa8ca5a7f51e140d64','c58f882ff52d02e15fa2d578f59a1679c96543c04dbaa18ba1a42d6a8d83812a'];

const pins={project:'ac0287252c7a442b705703523fe3a1915aef315df6453b3fdb444305223a13df',wasm:'03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652',zip:'b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1',loader:'2bf406022e920be4e1ff72c6e8ae0edfd14808e1cba5fd07499b344ff575c880'};
assert.equal(sha(readFileSync(join(source,'research-runner.mjs'))),'570943835c17cf577b6be6a818dca82b9f8255cdc027fec1128763004d96d66c','wrong site source');
const shim=['debug.js','fd.js','fs_mem.js','fs_opfs.js','index.js','strace.js','tsconfig.tsbuildinfo','wasi.js','wasi_defs.js'];
assert.equal(sha(JSON.stringify(shim.map(n=>[n,sha(readFileSync(join(dist,'shim/dist',n)))]))),'699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9','wrong WASI shim');
const wasm=readFileSync(join(dist,'python315-metered.wasm'));
const zip=gunzipSync(readFileSync(join(source,'fixtures/site-wasi/research-integrated.zip.gz')));
const lo=join(dist,'site-wasi-runtime.mjs');
assert.equal(wasm.length,44926129);assert.equal(zip.length,17059767);
assert.equal(sha(wasm),pins.wasm);assert.equal(sha(zip),pins.zip);assert.equal(sha(readFileSync(lo)),pins.loader);
assert.equal(input.project.sha256,pins.project);assert.equal(input.project.bytes,685);
assert.equal(sha(Buffer.from(input.project.base64,'base64')),pins.project);
assert.equal(input.directory.sha256,expectedDir);
const dir=Buffer.from(input.directory.base64,'base64');assert.equal(dir.length,1345891);assert.equal(sha(dir),expectedDir);
assert.deepEqual(input.dependency_zips.map(d=>sha(Buffer.from(d.base64,'base64'))),expectedDeps);
const {archiveSpec}=await import(pathToFileURL(join(dist,'archive-spec.mjs')));
const placeholders=Object.fromEntries(Object.keys(archiveSpec.paths).map(p=>[p,[0,0]]));
assert.equal(Object.keys(placeholders).length,204);
const {createWasiRunner}=await import(pathToFileURL(lo));
const guest=createWasiRunner(new WebAssembly.Module(wasm),zip,new Uint8Array(),placeholders);
const {researchCall}=await import(pathToFileURL(join(source,'research-runner.mjs')));
const {l1DirectoryFiles}=await import(pathToFileURL(join(source,'project-bundle.mjs')));
assert.equal(l1DirectoryFiles(dir).length,222);
const ledger=new Map();
let writes=0,callbacks=0,claims=0,terminalWrites=0,archives=0,invocations=0,guestMs=0,readonly=false;
const connection=()=>({
 head:async k=>{const r=ledger.get(k);return r?{etag:r.etag,size:r.body.length}:null;},
 get:async(k)=>{const r=ledger.get(k);if(!r)return null;const b=Buffer.from(r.body);
   return {etag:r.etag,size:b.length,body:new Response(b).body,json:async()=>JSON.parse(b.toString()),text:async()=>b.toString(),arrayBuffer:async()=>Uint8Array.from(b).buffer};},
 put:async(k,data,{onlyIf}={})=>{
   assert.equal(readonly,false,'attempted write during readback');
   const prior=ledger.get(k), match=onlyIf?.get('If-Match'), missing=onlyIf?.get('If-None-Match');
   if(match!==undefined&&match!==null&&match!==('"'+prior?.etag+'"')||missing==='*'&&prior)return null;
   const body=typeof data==='string'?Buffer.from(data):Buffer.from(data);
   const rec={body,etag:String(++writes)};
   ledger.set(k,rec);
   if(k.endsWith('/state.json')){
      const cur=JSON.parse(body),prev=prior&&JSON.parse(prior.body);
      if(cur.active?.state==='running'&&prev?.active?.state==='queued')claims++;
   }
   if(k.includes('/terminal/'))terminalWrites++;
   if(k.includes('/archived-result/'))archives++;
   return {etag:rec.etag,size:body.length};
 }
});
const tasks=[];
const callback=p=>{
 invocations++;
 assert.equal(p.language,'site-wasi-python');
 assert.equal(p.projectFiles.length,1);assert.equal(sha(p.projectFiles[0].data),pins.project);
 const started=performance.now();const r=guest(p.code,{...p.inputs,projectFiles:p.projectFiles,dependencyFiles:p.dependencyFiles,
 directoryFiles:p.directoryFiles,dependencyBootstrap:p.dependencyBootstrap,workspaceFiles:p.workspaceFiles});
 guestMs=performance.now()-started;return r;
};
const call=(name,a,context)=>researchCall(connection(),name,a,context,callback);
// Seed the oversized directory into simulated R2 by content ID. This is not a transfer test.
await connection().put('research-runner/v1/datasets/'+expectedDir,dir);
for(const x of [input.project,...input.dependency_zips]){
 const dataset=await call('runner_dataset_put',{base64:x.base64,expected_sha256:x.sha256});
 assert.equal(dataset.dataset_id,x.sha256);
}
const request_id='offline-optuna-sqlite-deferred-20261219-once';
writeFileSync(startedPath,JSON.stringify({request_id,pins,directory:expectedDir,dependencies:expectedDeps,utc:new Date().toISOString()})+'\n',{flag:'wx'});
const accepted=await call('runner_project_run',{project_id:pins.project,entry_module:input.entry_module,argv:[],request_id,inputs:options},{waitUntil(p){callbacks++;tasks.push(p);}});
assert.equal(accepted.state,'queued');assert.equal(accepted.dispatch,'wait_until');
await Promise.all(tasks);
assert.deepEqual([callbacks,claims,terminalWrites,archives,invocations],[1,1,1,1,1]);
const args={job_id:accepted.job_id},fp=accepted.execution_manifest.request_fingerprint;readonly=true;
const first=await call('runner_result',args);
if(first.state!=='succeeded') console.warn('terminal-not-successful',JSON.stringify(first));
assert.equal(first.state,'succeeded');assert.equal(first.stop_observed,true);assert.equal(first.result.exit_code,0);
assert.equal(first.result.stderr,'');assert.equal(first.result.stderr_truncated,false);assert.equal(first.result.stdout_truncated,false);
assert.equal(first.execution_manifest.runtime,'site-wasi-python');
assert.equal(first.execution_manifest.result_retention,'archived');
assert.equal(first.execution_manifest.project.project_id,pins.project);
assert.equal(first.execution_manifest.directory_dependency_id,expectedDir);
assert.deepEqual(first.execution_manifest.dependency_ids,expectedDeps);
const check=py('verify_stdout.py',first.result.stdout);
const savedNow=Date.now;
try {
 Date.now=()=>first.finished_at+86400001;
 const receipt=await call('runner_request_receipt',{request_id,expected_fingerprint:fp});
 const after=await call('runner_result',args);
 assert.deepEqual(first,after);
 assert.equal(receipt.job_id,first.job_id);assert.equal(receipt.request_fingerprint,fp);
 assert.equal(receipt.attempt_id,first.attempt_id);assert.equal(receipt.stop_observed,true);
 assert.equal(receipt.dispatch,'not_requested');
 assert.deepEqual([callbacks,claims,terminalWrites,archives,invocations],[1,1,1,1,1]);
 const terminal=JSON.stringify({
  scope:'isolated actual metered WASI on verified bundled donor; in-process researchCall, simulated R2 and +24h clock, no hosted call',
  archives:1,attempt_id:after.attempt_id,callback_count:callbacks,claim_count:claims,execution_manifest:after.execution_manifest,
  fuel_used:first.result.fuel_used,guest_ms:Math.round(guestMs*1000)/1000,independent:check,instances:invocations,
  job_id:first.job_id,output:after.result.stdout,project_bytes:input.project.bytes,pins, directory:{hash:expectedDir,bytes:dir.length,files:222}, dependencies:expectedDeps,
  plot_assets:'204 zero-byte placeholders; no plotting',receipt,readonly_after_simulated_expiry_same:true,
  real_site_r2_zip:'not tested',transport:'directory mock-R2 seed; dependency and project regular put; live transfer not tested', bundle:{wheel_files:input.optuna_directory_files,omitted_out_of_scope:input.omitted_out_of_scope,compatibility_edits:input.compatibility_edits},source_commit:'685e18134ccd34147fe5642e724baf42fcde4b73',
  stdout_sha256:sha(after.result.stdout),terminal_writes:terminalWrites,utc:new Date().toISOString(),writes,
 });
 writeFileSync(terminalPath,terminal+'\n',{flag:'wx'});
 console.log(terminal);
} finally {Date.now=savedNow;}
