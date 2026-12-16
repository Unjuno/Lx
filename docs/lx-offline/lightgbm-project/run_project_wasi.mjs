import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {fileURLToPath,pathToFileURL} from 'node:url';

const workerPins={
 'worker.mjs':'b7293e9470971170710651394166d3b1ef80f15b',
 'research-runner.mjs':'5a2ca35d190e61d9385049b56418bf37aaa7e796',
 'project-bundle.mjs':'64b2416507a6db201eaa811ab50c342051018964',
 'runner-diagnostics.mjs':'e1d1452d27dd285dbd70e6bb5a35ab91ea500957',
 'multipart-probe.mjs':'a01107eb92424b730104ed2729943304d2936b3c',
 'numeric.mjs':'cda108658289051c0929ebbe7898126f150523fe',
 'l1-script.mjs':'8a0149082a4815a9cb26d43472c881990e36078b',
 'transfer-session.mjs':'5c8689561d7e5fbf693588a05bd2fb1a28fe59ec'
};
const runtimePins={
 "wasm": "e4be25d4a10a0271aa9c5fb6a3aebc29f26438fcec459ae436e5f2a8d726f3f5",
 "stdlib": "6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276",
 "loader": "10db98df3149ab8200c939926486459058529dc0575ddc60858b2b35bf2f46c1",
 "shim_dist": "699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9",
 "shim_package": "4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c",
 "node": "564f3d4289b0ce68b048c6ec3555e7b37154ff4419409c7f1319ab211609d9cd",
 "plot_assets": "empty-test-placeholders-204",
 "effective_fuel_fit": 130000000,
 "effective_fuel_predict": 100000000
};
const expectedImports=["args_get","args_sizes_get","environ_get","environ_sizes_get","clock_res_get","clock_time_get","fd_advise","fd_close","fd_datasync","fd_fdstat_get","fd_fdstat_set_flags","fd_filestat_get","fd_filestat_set_size","fd_filestat_set_times","fd_pread","fd_prestat_get","fd_prestat_dir_name","fd_pwrite","fd_read","fd_readdir","fd_seek","fd_sync","fd_tell","fd_write","path_create_directory","path_filestat_get","path_filestat_set_times","path_link","path_open","path_readlink","path_remove_directory","path_rename","path_symlink","path_unlink_file","poll_oneoff","proc_exit","sched_yield","random_get","sock_accept","sock_recv","sock_send","sock_shutdown"];
const hash=b=>createHash('sha256').update(b).digest('hex');
const build=hash(JSON.stringify({schema:'lx.offline-project-runtime/v1',workerPins,runtimePins}));
const args=process.argv.slice(2);
if(args.length===1 && args[0]==='--runtime-build'){console.log(build);process.exit(0);}
assert.ok(args.length===5 || args.length===6,
 "usage: run_project_wasi.mjs WORKER_SOURCE WASM STDLIB PROJECT_LOADER PREPARED [DURABLE_START_COMMIT]");
const [base,wamPath,zipPath,loaderPath,dir,startCommit]=args;
const doRun=startCommit!==undefined;
assert.ok(!doRun || /^[0-9a-f]{40}$/.test(startCommit));
assert.equal(process.version,'v24.24.0');
assert.equal(hash(fs.readFileSync(process.execPath)),runtimePins.node);
function read(p,n){
 const st=fs.lstatSync(p);
 assert.ok(st.isFile()&&st.size>0&&st.size<=n,String(p));
 return fs.readFileSync(p);
}
function pin(p,n,h){
 const b=read(p,n);
 assert.equal(b.length,n,String(p));
 assert.equal(hash(b),h,String(p));
 return b;
}
function gitBlob(p){
 const b=read(p,65536);
 return createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
}
for(const [f,expected] of Object.entries(workerPins))assert.equal(gitBlob(path.join(base,f)),expected,f);
const wasm=pin(wamPath,21067493,runtimePins.wasm),zip=pin(zipPath,14055590,runtimePins.stdlib);
pin(loaderPath,5142,runtimePins.loader);
const shim=path.join(path.dirname(loaderPath),'shim');
const shimDist=path.join(shim,'dist');
assert.equal(hash(JSON.stringify(fs.readdirSync(shimDist).sort().map(name=>[name,hash(read(path.join(shimDist,name),65536))]))),runtimePins.shim_dist);
pin(path.join(shim,'package.json'),1373,runtimePins.shim_package);
const project=read(path.join(dir,"project.zip"),256*1024);
const prepared=JSON.parse(read(path.join(dir,"manifest.json"),16384));
const upload=JSON.parse(read(path.join(dir,"dataset-put.args.json"),352*1024));
const submit=JSON.parse(read(path.join(dir,"project-run.args.json"),4096));
const expectedProject=hash(project);
assert.equal(prepared.project_id,expectedProject);
assert.equal(prepared.project_bytes,project.length);
assert.equal(prepared.runtime_build,build);
assert(["fit","predict"].includes(prepared.action));
const effectiveFuel=prepared.action==="fit"?runtimePins.effective_fuel_fit:runtimePins.effective_fuel_predict;
assert.deepEqual(submit,{project_id:expectedProject,request_id:prepared.request_id,entry_module:"lx_lightgbm_table",argv:[]});
assert.deepEqual(upload,{expected_sha256:expectedProject,base64:project.toString("base64")});
for (const f of ["accepted.json","result.json","terminal.json","certificate","dispatch-reserved.json","dispatch-bound.json"]) {
 assert.throws(()=>fs.lstatSync(path.join(dir,f)),{code:"ENOENT"});
}
const pythonTool=fileURLToPath(new URL("project_tool.py",import.meta.url));
assert.equal(hash(read(pythonTool,16384)),"4dd6d465e7a8dac290b24365c5d91daee410ccfef14e5b0b7fa7ea075ad1f92d");

// Compiling admits format and import checks without creating or running an instance.
function leb(b,i){let n=0;for(let k=0;k<5;k++){assert.ok(i<b.length);const c=b[i++];n+=(c&127)*2**(7*k);if(c<128){assert.ok(n<=0xffffffff);return[n,i]}}throw Error('bad uleb')}
const sections=new Map();
for(let i=8;i<wasm.length;){const id=wasm[i++],[n,p]=leb(wasm,i);assert.ok(p+n<=wasm.length&&(!id||!sections.has(id)));if(id)sections.set(id,wasm.subarray(p,p+n));i=p+n;}
assert.ok(!sections.has(8));
assert.deepEqual(sections.get(5),Buffer.from([1,1,0x80,5,0x80,12]));
const module=new WebAssembly.Module(wasm);
assert.deepEqual(WebAssembly.Module.imports(module),
 expectedImports.map(name=>({module:"wasi_snapshot_preview1",name,kind:"function"})));
assert.deepEqual(WebAssembly.Module.exports(module).map(x=>[x.name,x.kind]),[['memory','memory'],['_start','function'],['__l1_remaining','global']]);

globalThis.fetch=()=>{throw Error('offline test');};
let instances=0, callbacks=0;
const original=WebAssembly.Instance;
WebAssembly.Instance=new Proxy(original,{construct(t,a){
 assert.ok(doRun,'guest forbidden in preflight');
 assert.equal(++instances,1,'no second guest allowed');
 return Reflect.construct(t,a);
}});
const {createWasiRunner}=await import(pathToFileURL(loaderPath).href);
const run=createWasiRunner(module,zip,new Uint8Array(0),
 Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]));
globalThis.l1BuildRuntimeDigest=build;
let guestMs=null;
globalThis.l1LoadWasi=async()=>({runWasi(code,options,bucket){
 assert.ok(doRun && bucket===storage);
 assert.equal(++callbacks,1);
 assert.deepEqual(Object.keys(options).filter(k=>options[k]!==undefined),['projectFiles']);
 assert.equal(options.projectFiles.length,1);
 assert.equal(options.projectFiles[0].name,'project.zip');
 assert.equal(hash(options.projectFiles[0].data),expectedProject);
 assert.equal(hash(code),started.active.execution_manifest.source_sha256);
 const t=performance.now();
 // The verified normal-project loader is unchanged; no output artifact,
 // direct workspace, external dataset, plotting asset or dependency is supplied.
 try{return run(code,{projectFiles:options.projectFiles,fuel:effectiveFuel});}finally{guestMs=performance.now()-t;}
}});
const {default:worker}=await import(pathToFileURL(path.join(base,'worker.mjs')).href);
const entries=new Map(), settled=[];
let etags=0, rpc=0, claims=0, terminalWrites=0, started;
const storage={
 async put(key,value,{onlyIf}={}){
  const prior=entries.get(key);
  if(onlyIf?.has('If-None-Match')&&prior ||
     onlyIf?.has('If-Match')&&onlyIf.get('If-Match')!=='"'+prior?.etag+'"')return null;
  const body=typeof value==='string'?value:new Uint8Array(value);
  if(typeof body==='string'&&body[0]==='{'){
   const parsed=JSON.parse(body);
   if(parsed.active?.state==='running'){started=parsed;claims+=1;}
   if(key.startsWith('research-runner/v1/terminal/'))terminalWrites+=1;
  }
  const item={body,etag:String(++etags)};entries.set(key,item);return {etag:item.etag};
 },
 async get(key){
  const item=entries.get(key);
  if(!item)return null;
  const {body,etag}=item;
  return typeof body==='string'?{etag,json:async()=>JSON.parse(body)}:{size:body.byteLength,body:new Response(body).body};
 }};
const env={PROBE_LOG:storage};
async function call(name,arguments_,ctx){
 const id=++rpc;
 const response=await worker.fetch(new Request('https://lx.invalid/mcp',{
   method:'POST',headers:{'content-type':'application/json'},
   body:JSON.stringify({jsonrpc:'2.0',id,method:'tools/call',params:{name,arguments:arguments_}})
 }),env,ctx);
 assert.equal(response.status,200);
 const r=await response.json();
 assert.equal(r.id,id);
 assert.equal(r.jsonrpc,'2.0');
 assert.ok(r.result?.structuredContent,JSON.stringify(r));
 assert.deepEqual(JSON.parse(r.result.content[0].text),r.result.structuredContent);
 return r.result.structuredContent;
}
const manifest={
 schema:"lx.lightgbm-project-route/v1",scope:"in-process repository MCP and simulated object store; actual archived WASI only when run",
 protocol_commit:"b3abd22bd9901a450ec5b4b6b6ee73b40807c623",worker_pins:workerPins,runtime_pins:runtimePins,runtime_build:build,node:process.version,
 profile:prepared,memory_initial_mib:40,memory_max_mib:96,route_manifest_fuel_cap:650000000,effective_fuel_cap:effectiveFuel,stdout_cap:4000,stderr_cap:2000,
};
const caps=await call('runner_capabilities',{});
assert.equal(caps.runtime_build,build);
assert.equal(instances,0);
if(!doRun){
 console.log(JSON.stringify({...manifest,state:'preflight',admitted:true,instances,callbacks,claims,terminal_writes:terminalWrites}));
 process.exit(0);
}
const command=(args)=>{
 const r=spawnSync("python3",["-IB",pythonTool,...args],{encoding:"utf8",timeout:12000,maxBuffer:24576});
 assert.equal(r.status,0,String(r.stderr||r.error).slice(0,1400));
 return JSON.parse(r.stdout);
};
const write=(name,data)=>fs.writeFileSync(path.join(dir,name),JSON.stringify(data)+"\n",{flag:"wx",mode:0o600,flush:true});
let accepted,result,readback,receipt,certificate,err,recover,submissions=0;
try{
 const reserved=command(["reserve",dir]);
 assert.equal(reserved.request_id,prepared.request_id);
 const stored=await call('runner_dataset_put',upload);
 assert.deepEqual(stored,{dataset_id:expectedProject,bytes:project.byteLength,status:'created'});
 ++submissions;
 accepted=await call('runner_project_run',submit,{waitUntil(promise){settled.push(promise);}});
 assert.equal(accepted.dispatch,'wait_until');
 assert.equal(accepted.state,'queued');
 assert.equal(settled.length,1);
 write("accepted.json",accepted);
 const linked=command(["bind",dir,path.join(dir,"accepted.json")]);
 assert.equal(linked.job_id,accepted.job_id);
 // The submit acknowledgment is durable; simulate losing the *result*
 // delivery instead. No request-ID lookup is supported by this worker.
 await settled[0];
 const original=JSON.parse(read(path.join(dir,"dispatch-bound.json"),8192));
 const discarded=await call("runner_result",{job_id:original.job_id});
 assert.equal(discarded.stop_observed,true);
 const discardedDigest=hash(JSON.stringify(discarded));
 result=await call("runner_result",{job_id:original.job_id});
 readback=await call("runner_result",{job_id:original.job_id});
 assert.equal(discardedDigest,hash(JSON.stringify(result)));
 assert.deepEqual(result,readback);
 recover={stage:"recover lost result reply by durable acknowledged job ID",
   job_id:original.job_id,request_id:original.request_id,discarded_result_sha256:discardedDigest,
   recovered_result_sha256:hash(JSON.stringify(result)),submit_calls:submissions,result_reads:3,
   guest_instances:instances,claims,terminal_writes:terminalWrites};
 assert.equal(submissions,1);
 assert.equal(instances,1);
 assert.equal(callbacks,1);
 assert.equal(claims,1);
 assert.equal(terminalWrites,1);
 assert.equal(started.active.id,accepted.job_id);
 assert.equal(started.active.attempt_id,result.attempt_id);
 assert.ok(started.active.start_committed_at<=result.finished_at);
 const terminalKey='research-runner/v1/terminal/'+accepted.job_id+'/'+result.attempt_id+'.json';
 receipt=await (await storage.get(terminalKey)).json();
 assert.equal(receipt.stop_observed,true);
 assert.deepEqual(receipt.outcome.result,result.result);
 assert.equal(result.result.language,'site-wasi-python');
 assert.equal(result.result.python_version,'3.15.2');
 assert.equal(JSON.parse(result.result.stdout).schema,"lx.lightgbm.table/v1");
 write("result.json",result);
 certificate=command(["certify",dir,path.join(dir,"accepted.json"),
   path.join(dir,"result.json"),path.join(dir,"certificate")]);
 assert.equal(certificate.job_id,accepted.job_id);
 assert.equal(certificate.action,prepared.action);
}catch(e){err=String(e).slice(0,1500);}
const terminal={...manifest,state:"terminal",start_commit:startCommit,verified:!err,
 utc:new Date().toISOString(),instances,callbacks,claims,terminal_writes:terminalWrites,
 repeat_read_identical:!!readback&&JSON.stringify(readback)===JSON.stringify(result),
 guest_elapsed_ms:guestMs,accepted,result,receipt,certificate,recovery:recover,submit_calls:submissions,error:err};
fs.writeFileSync(path.join(dir,"terminal.json"),JSON.stringify(terminal,null,2)+"\n",{flag:"wx",mode:0o600});
console.log(JSON.stringify({verified:terminal.verified,action:prepared.action,instances,claims,terminal_writes:terminalWrites,
 guest_elapsed_ms:guestMs,job_id:accepted?.job_id,fuel_used:result?.result?.fuel_used,error:err}));

if(err)process.exitCode=1;
