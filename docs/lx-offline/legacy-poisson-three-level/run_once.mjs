import assert from 'node:assert/strict';
import {readFileSync as read,writeFileSync as write,existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {gunzipSync} from 'node:zlib';
import {spawnSync} from 'node:child_process';
import {pathToFileURL,fileURLToPath} from 'node:url';
import {join,resolve,dirname} from 'node:path';
import {performance} from 'node:perf_hooks';

const here=dirname(fileURLToPath(import.meta.url));
const [sourceArg,distArg,preparedArg,journalArg]=process.argv.slice(2);
assert.equal(process.argv.length,6);
const [src,dist,prepared,journal]=[sourceArg,distArg,preparedArg,journalArg].map(x=>resolve(x));
const start=journal+'.started.json', terminal=journal+'.terminal.json';
assert.ok(!existsSync(start)&&!existsSync(terminal),'no replay; inspect existing journal');
const sha=b=>createHash('sha256').update(b).digest('hex');
const pin={source:'570943835c17cf577b6be6a818dca82b9f8255cdc027fec1128763004d96d66c',
  wasm:'03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652',
  zip:'b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1',
  loader:'2bf406022e920be4e1ff72c6e8ae0edfd14808e1cba5fd07499b344ff575c880',
  shim:'699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9'};
const work=join(src,'research-runner.mjs'),lo=join(dist,'site-wasi-runtime.mjs');
const wasm=read(join(dist,'python315-metered.wasm'));
const zip=gunzipSync(read(join(src,'fixtures/site-wasi/research-integrated.zip.gz')));
const shim=['debug.js','fd.js','fs_mem.js','fs_opfs.js','index.js','strace.js','tsconfig.tsbuildinfo','wasi.js','wasi_defs.js'];
assert.equal(sha(JSON.stringify(shim.map(n=>[n,sha(read(join(dist,'shim/dist',n)))]))),pin.shim);
assert.equal(sha(read(work)),pin.source);assert.equal(sha(read(lo)),pin.loader);
assert.equal(sha(wasm),pin.wasm);assert.equal(sha(zip),pin.zip);
const local=JSON.parse(read(join(prepared,'manifest.json')));
const project=read(join(prepared,'project.zip')), dep=read(join(prepared,'directory.lxd'));
assert.equal(sha(project),local.project_id);assert.equal(sha(dep),local.directory_dependency_id);
const {l1DirectoryFiles}=await import(pathToFileURL(join(src,'project-bundle.mjs')));
assert.equal(l1DirectoryFiles(dep).length,local.directory_files);
const {researchCall}=await import(pathToFileURL(work));
const {createWasiRunner}=await import(pathToFileURL(lo));
const {archiveSpec}=await import(pathToFileURL(join(dist,'archive-spec.mjs')));
const table=Object.fromEntries(Object.keys(archiveSpec.paths).map(n=>[n,[0,0]]));
assert.equal(Object.keys(table).length,204);
globalThis.fetch=()=>{throw new Error("isolated mock only")};
const guest=createWasiRunner(new WebAssembly.Module(wasm),zip,new Uint8Array(),table);
const store=new Map(), tasks=[];
let readonly=false, invocations=0, callbacks=0,claims=0, terminalWrites=0, archives=0, writes=0, guestMs=0;
const con=()=>({
 head:async (k)=>{const e=store.get(k);return e?{etag:e.etag,size:e.bytes.length}:null;},
 get:async (k)=>{const e=store.get(k);if(!e)return null;const b=Buffer.from(e.bytes);
   return {etag:e.etag,size:b.length,body:new Response(b).body,json:async()=>JSON.parse(b.toString()),
    text:async()=>b.toString(),arrayBuffer:async()=>Uint8Array.from(b).buffer};},
 put:async(k,value,{onlyIf}={})=>{
   assert.equal(readonly,false,'unexpected readback mutation');
   const prev=store.get(k), m=onlyIf?.get('If-Match');
   if(m!=null&&m!=='"'+prev?.etag+'"'||onlyIf?.get('If-None-Match')==='*'&&prev)return null;
   const bytes=Buffer.from(value);const etag=String(++writes);
   store.set(k,{bytes,etag});
   if(k.endsWith('/state.json')&&prev&&JSON.parse(prev.bytes).active?.state==='queued'&&
     JSON.parse(bytes).active?.state==='running')claims++;
   if(k.includes('/terminal/'))terminalWrites++;
   if(k.includes('/archived-result/'))archives++;
   return {etag,size:bytes.length};
 }
});
function callback(p){
 assert.equal(++invocations,1,'this fixture runs only once');
 assert.equal(p.language,'site-wasi-python');
 assert.equal(sha(p.projectFiles[0].data),local.project_id);
 assert.equal(p.directoryFiles.length,local.directory_files);
 const t=performance.now();
 const r=guest(p.code,{...p.inputs,projectFiles:p.projectFiles,directoryFiles:p.directoryFiles,
          dependencyFiles:p.dependencyFiles,dependencyBootstrap:p.dependencyBootstrap});
 guestMs=performance.now()-t;
 return r;
}
const call=(name,args,context)=>researchCall(con(),name,args,context,callback);
const opts={fuel:650000000,retain_result:true,directory_dependency_id:local.directory_dependency_id};
const rid='offline-old-poisson-3depths-'+journal.split('/').at(-1);
const meta={scope:'actual local WASI with genuine v71 source handler, public compact donor, in-process mock R2 only',
            pins:pin,project:local,request_id:rid,opts,placeholder_assets:204,
            started_utc:new Date().toISOString()};
write(start,JSON.stringify(meta)+'\n',{flag:'wx'});
const put=await call('runner_dataset_put',{base64:project.toString('base64'),expected_sha256:local.project_id});
assert.equal(put.dataset_id,local.project_id);
await con().put('research-runner/v1/datasets/'+local.directory_dependency_id,dep);
const accepted=await call('runner_project_run',{project_id:local.project_id,entry_module:local.entry_module,argv:[],request_id:rid,inputs:opts},
   {waitUntil(p){callbacks++;tasks.push(p);}});
assert.equal(accepted.state,'queued');
await Promise.all(tasks);
readonly=true;
const first=await call('runner_result',{job_id:accepted.job_id});
const evidence={...meta,guest_ms:guestMs,callbacks,claims,terminalWrites,archives,invocations,writes,output:first,
  std_output_sha256:sha(first.result?.stdout??''),storage:'directory staged under its hash into mock R2'};
if(first.state==='succeeded'){
 assert.equal(first.stop_observed,true);assert.equal(first.result.exit_code,0);
 assert.equal(first.result.stderr,'');assert.deepEqual([callbacks,claims,terminalWrites,archives,invocations],[1,1,1,1,1]);
 const checked=spawnSync('python3',['-IB',join(here,'verify_stdout.py')],
              {input:first.result.stdout,encoding:'utf8',timeout:10000});
 assert.equal(checked.status,0,checked.stderr);
 evidence.certificate=JSON.parse(checked.stdout);
 const date=Date.now;
 try {
   Date.now=()=>first.finished_at+86400001;
   const receipt=await call('runner_request_receipt',{request_id:rid,expected_fingerprint:accepted.execution_manifest.request_fingerprint});
   const after=await call('runner_result',{job_id:receipt.job_id});
   assert.equal(receipt.attempt_id,first.attempt_id);assert.equal(receipt.dispatch,'not_requested');
   assert.deepEqual(first,after);
   evidence.receipt=receipt;evidence.same_after_mock_24h=true;
 } finally {Date.now=date;}
}
write(terminal,JSON.stringify(evidence,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify({state:first.state,exit:first.result?.exit_code,proof:evidence.certificate,
        same_after_mock_24h:evidence.same_after_mock_24h, guest_ms:guestMs, guest_count:invocations,
        fuel:first.result?.fuel_used,stderr:first.result?.stderr}));
