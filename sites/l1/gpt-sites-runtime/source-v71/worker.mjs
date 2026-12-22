import {numericTool,runNumeric} from "./numeric.mjs";
import {researchTools,researchCall,l1TransferRawPut} from "./research-runner.mjs";
const site = 'L1';
const allowed = [0,250000,1000000,4000000];
const headers = {'cache-control':'private, no-store','x-content-type-options':'nosniff'};
const json = (body,status=200) => Response.json(body,{status,headers});
const probeID=/^[a-f0-9]{8}$/;
const probeSchema={type:'object',properties:{probe_id:{type:'string',pattern:'^[a-f0-9]{8}$'}},required:['probe_id'],additionalProperties:false};
const probeTools=[
 {name:'disconnect_probe',title:'Run a single short L1 disconnect probe',description:'Runs a single 5-second bounded probe with brief integer work, logging start and finish to private storage. No auto repetition, no remote requests.',inputSchema:probeSchema,annotations:{readOnlyHint:false,openWorldHint:false}},
 {name:'disconnect_probe_status',title:'Read the status of a L1 disconnect probe',description:'Reads the private start/end marker for the same probe ID.',inputSchema:probeSchema,annotations:{readOnlyHint:true,openWorldHint:false}}
];
async function runProbe(env,name,a,req){
 if(!a||typeof a.probe_id!=='string'||!probeID.test(a.probe_id)||!env.PROBE_LOG)return {phase:'invalid_or_storage_unavailable'};
 const key='probe/'+a.probe_id;
 if(name!=='disconnect_probe'){
  const existing=await env.PROBE_LOG.get(key);
  return existing?await existing.json():{phase:'not_started'};
 }
 const startedAt=Date.now();
 const starting={phase:'started',started_at:startedAt,probe_id:a.probe_id};
 await env.PROBE_LOG.put(key,JSON.stringify(starting));
 const signal=req.signal;
 await new Promise(resolve=>{
  if(signal.aborted){resolve();return;}
  const stop=()=>{clearTimeout(timer);resolve();};
  const timer=setTimeout(()=>{signal.removeEventListener('abort',stop);resolve();},5000);
  signal.addEventListener('abort',stop,{once:true});
 });
 const seen=signal.aborted;
 const completed={...starting,phase:seen?'abort_observed':'finished',abort_observed:seen,ended_at:Date.now(),checksum:seen?null:calculate(250000)};
 await env.PROBE_LOG.put(key,JSON.stringify(completed));
 return completed;
}
const pythonProbeTool={name:'runner_probe_site_python',title:'Start bundled CPython inside L1',description:'Runs one fixed small CPython expression in the same Site Worker using bundled WebAssembly. Accepts no source code or input. Does not test NumPy or use an external runner.',inputSchema:{type:'object',properties:{},additionalProperties:false},annotations:{readOnlyHint:true,openWorldHint:false,idempotentHint:true}};
const numpyProbeTool={name:'runner_probe_site_numpy',title:'Run bundled NumPy inside L1',description:'Runs one fixed three-element dot product in bundled CPython and NumPy in the same Site Worker. No user code or input, network, or external runner.',inputSchema:{type:'object',properties:{},additionalProperties:false},annotations:{readOnlyHint:true,openWorldHint:false,idempotentHint:true}};
const fixedProbeTool={name:'runner_probe_wasm',title:'Check bundled WebAssembly inside existing L1 Site',description:'Run one fixed constant-return WebAssembly fixture with no user inputs, host access or downloads. This is not Python.',inputSchema:{type:'object',properties:{},additionalProperties:false},annotations:{readOnlyHint:true,openWorldHint:false,idempotentHint:true}};
export async function fixedWasmProbe(module){
 if(!(module instanceof WebAssembly.Module))return {code:'site_wasm_module_unavailable',runtime:'site_worker'};
 const instance=await WebAssembly.instantiate(module,{});
 return {runtime:'site_worker',wasm_module:true,value:instance.exports.run()};
}
const protocol = '2026-07-28';
const tool = {name:'benchmark_worker',title:'Run one bounded '+site+' computation',description:'Measures end-to-end latency with a fixed, bounded synthetic integer computation, or a zero-work control. Returns checksum and iterations, never a physical CPU core ID. No network, storage, background tasks, or external inputs.',inputSchema:{type:'object',properties:{iterations:{type:'integer',enum:allowed}},required:['iterations'],additionalProperties:false},annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false}};
export function calculate(n){
 let x=0x9e3779b9|0;
 for(let i=0;i<n;i++){
  x^=Math.imul(i,0x85ebca6b);
  x=Math.imul(x^(x>>>16),0x7feb352d);
  x=Math.imul(x^(x>>>15),0x846ca68b);
  x^=x>>>16;
 }
 return (x>>>0).toString(16).padStart(8,'0');
}
function measure(a,req) {
 if(!a || Array.isArray(a) || Object.keys(a).length!==1 || !allowed.includes(a.iterations)) return null;
 return {site,iterations:a.iterations,checksum:calculate(a.iterations),physicalCpuCore:null,cpuTimeMs:null,edgeRegion:req.cf?.colo??null};
}
async function parse(req,limit){
 const reader=req.body?.getReader();
 if(!reader)throw 400;
 const buf=new Uint8Array(limit);let n=0;
 try {
  while(true){const {done,value}=await reader.read();if(done)break;if(n+value.length>buf.length){await reader.cancel();throw 413;}buf.set(value,n);n+=value.length;}
  return JSON.parse(new TextDecoder().decode(buf.subarray(0,n)));
 } catch (e) {throw e===413?413:400;}
}
const page=`<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>${site} / Sites 並列計算ベンチマーク</title><style>
:root{color-scheme:dark;font:17px system-ui;background:#111827;color:#f1f5ff}body{margin:0}main{max-width:42rem;margin:auto;padding:clamp(1rem,5vw,3.5rem)}small{color:#a8c9fc;font:600 .85rem system-ui;letter-spacing:.12em}h1{font-size:clamp(2rem,8vw,4rem);margin:.35em 0}p{line-height:1.65}fieldset{margin:1.7rem 0;border:1px solid #465578;border-radius:.7rem;padding:1rem}button,select{font:inherit;padding:.6rem .85rem;border:1px solid #6479a9;border-radius:.45rem}button{background:#a8c9fc;color:#101722;font-weight:700;cursor:pointer}button:disabled{opacity:.55}a{color:#a8c9fc}output{display:block;white-space:pre-wrap;overflow-wrap:anywhere;min-height:4rem}label{display:block;margin-bottom:.6rem}code{font-family:ui-monospace,monospace}</style></head>
<body><main><small>CHATGPT SITES · 本人限定の試験</small><h1>${site}</h1><p>このサイトのサーバーで、決まった回数の整数演算を1回だけ実行します。ブラウザからの往復時間と、結果が同じかを照合するための値を表示します。</p>
<fieldset><legend>処理量</legend><label for="n">反復回数</label><select id="n"><option value="0">0 回（通信のみ）</option><option value="250000">25 万回</option><option value="1000000" selected>100 万回</option><option value="4000000">400 万回</option></select> <button id="run">1回測る</button></fieldset>
<output id="out" aria-live="polite">未計測</output><p>往復時間は通信・待機・計算を含みます。物理CPUコア番号とCPU使用時間は、このアプリから取得できません。自動の連続実行は行いません。</p>
<p>JSON API: <code>POST /api/benchmark</code><br>MCP: <code>benchmark_worker</code></p></main>
<script>
document.querySelector('#run').addEventListener('click',async(e)=>{
 const button=e.currentTarget,out=document.querySelector('#out');button.disabled=true;out.textContent='測定中…';
 try{const start=performance.now();
 const response=await fetch('/api/benchmark',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({iterations:Number(document.querySelector('#n').value)}),signal:AbortSignal.timeout(8000)});
 if(!response.ok)throw Error('HTTP '+response.status);
 const data=await response.json(),ms=performance.now()-start;
 out.textContent=[data.iterations.toLocaleString()+' 回完了','往復 '+ms.toFixed(1)+' ms','照合値 '+data.checksum,'処理地点 '+(data.edgeRegion||'取得不可'),'物理CPUコア番号: 取得不可'].join(String.fromCharCode(10));
 }catch(err){out.textContent='測定できませんでした: '+err.message;}finally{button.disabled=false;}
});
</script></body></html>`;
export default {async fetch(req,env={},ctx){
 const path=new URL(req.url).pathname;
 if(path==='/'&&req.method==='GET')return typeof lxOpsPage==='string'?
  new Response(lxOpsPage,{headers:{...headers,'content-type':'text/html; charset=utf-8','content-security-policy':lxOpsCSP}}):
  new Response('L1 private runner',{headers});
 if(path==='/api/lx/ops/v1/status'||path==='/api/lx/ops/v1/export'){
  if(req.method!=='GET')return json({error:'method_not_allowed'},405);
  if(!env.PROBE_LOG||typeof rrRead!=='function')return json({error:'ledger_unavailable'},503);
  try{
   const {state}=await rrRead(env.PROBE_LOG);
   const out=lxOpsSnapshot(state,Date.now(),rrretention,rrBuild());
   if(path.endsWith('/status'))return json(out);
   return Response.json(lxOpsExport(out),{headers:{...headers,'content-disposition':'attachment; filename="lx-l1-jobs.json"'}});
  }catch{return json({error:'ledger_unavailable'},503);}
 }
 const upload=path.match(/^\/api\/dataset-chunk\/([0-9a-f]{64})\/(0|[1-9][0-9]{0,8})$/);
 if(upload){
  if(req.method!=='PUT')return json({error:'method_not_allowed'},405);
  if(req.headers.has('Origin')&&req.headers.get('Origin')!==new URL(req.url).origin)
   return json({code:'cross_origin_forbidden'},403);
  try{const {status,...body}=await l1TransferRawPut(env.PROBE_LOG,req,upload[1],Number(upload[2]));return json(body,status);}
  catch{return json({code:'storage_or_stream_error'},503);}
 }
 if(path!=='/api/benchmark'&&path!=='/mcp')return json({error:'not_found'},404);
 if(req.method!=='POST')return json({error:'method_not_allowed'},405);
 let p;try{p=await parse(req,path==='/mcp'?104*1024:1024);}catch(status){return json({error:'invalid_body'},status);}
 if(path==='/api/benchmark'){
  const result=measure(p,req);return result?json(result):json({error:'supported_iterations',allowed},400);
 }
 if(p?.jsonrpc!=='2.0')return json({error:'invalid_rpc'},400);
 const reply=result=>json({jsonrpc:'2.0',id:p.id??null,result});
 const fail=(code,message)=>json({jsonrpc:'2.0',id:p.id??null,error:{code,message}});
 switch(p.method){
  case 'server/discover':return reply({supportedVersions:[protocol],capabilities:{tools:{}}});
  case 'initialize':return reply({protocolVersion:['2025-11-25',protocol].includes(p.params?.protocolVersion)?p.params.protocolVersion:protocol,capabilities:{tools:{}},serverInfo:{name:site,version:'1.0.0'}});
  case 'ping':return reply({});
  case 'tools/list':return reply({tools:[tool,...probeTools,numericTool,...researchTools,fixedProbeTool,pythonProbeTool,numpyProbeTool]});
  case 'tools/call':{
   if(p.params?.name===pythonProbeTool.name||p.params?.name===numpyProbeTool.name){
    if(Object.keys(p.params.arguments??{}).length)return fail(-32602,'No input is accepted');
    const probe=typeof l1LoadCPython==='undefined'?{status:'blocked',stage:'python_bundle_missing'}:
      await l1LoadCPython().then(mod=>p.params.name===numpyProbeTool.name?(mod.runFixedNumpy?.()??{status:'blocked',stage:'numpy_bundle_missing'}):mod.runFixedPython()).catch(e=>({status:'blocked',stage:'python_module_import',diagnostic:String(e?.message??e).slice(0,180)}));
    return reply({structuredContent:probe,content:[{type:'text',text:JSON.stringify(probe)}]});
   }
   if(p.params?.name===fixedProbeTool.name){
    if(Object.keys(p.params.arguments??{}).length)return fail(-32602,'No input is accepted');
    const probe=await fixedWasmProbe(typeof l1FixedModule==='undefined'?null:l1FixedModule);
    return reply({structuredContent:probe,content:[{type:'text',text:JSON.stringify(probe)}]});
   }
   if(researchTools.some(x=>x.name===p.params?.name)){
    const r=await researchCall(env.PROBE_LOG,p.params.name,p.params.arguments,ctx,program=>program.language==='site-wasi-python'?(typeof l1LoadWasi==='undefined'?Promise.reject(Error('WASI bundle missing')):l1LoadWasi().then(m=>m.runWasi(program.code,{...program.inputs,workspaceFiles:program.workspaceFiles,datasetBytes:program.datasetBytes,datasetFiles:program.datasetFiles,projectFiles:program.projectFiles,dependencyFiles:program.dependencyFiles,directoryFiles:program.directoryFiles,dependencyBootstrap:program.dependencyBootstrap},env.PROBE_LOG))):(typeof l1LoadCPython==='undefined'?Promise.reject(Error('CPython bundle missing')):l1LoadCPython().then(m=>m.runUserSitePython(program))));
    if(p.params.name==='runner_transfer_probe'&&r.fault_probe_commit==='after_durable_commit_before_success_response'&&!r.already_received){
     const body=new ReadableStream({pull(controller){controller.error(new Error('l1_p0_ack_fault'));}});
     return new Response(body,{status:503,headers:{'Cache-Control':'no-store','Content-Type':'application/json'}});
    }
    if(p.params.name==='runner_artifact_read'||p.params.name==='runner_result'&&r.result?.artifact){
     // Keep the existing result tool a usable delivery path while newly
     // advertised tools are still propagating through some MCP clients.
     const binary=p.params.name==='runner_artifact_read'?r:
       await researchCall(env.PROBE_LOG,'runner_artifact_read',{job_id:r.job_id});
     if(binary.blob){
      const {blob,...metadata}=binary;
      const uri='l1-artifact://jobs/'+metadata.job_id+'/'+metadata.attempt_id+'/plot.png';
      const dto=p.params.name==='runner_result'?{...r,artifact_uri:uri}:{...metadata,uri};
      return reply({structuredContent:dto,content:[{type:'resource',resource:{uri,mimeType:metadata.mime_type,blob}}]});
     }
     if(p.params.name==='runner_result'){
      const dto={...r,artifact_retrieval:{code:binary.code??'artifact_unavailable'}};
      return reply({structuredContent:dto,content:[{type:'text',text:JSON.stringify(dto)}]});
     }
    }
    const summary=p.params.name==='runner_transfer_read'&&r.base64?{dataset_id:r.dataset_id,offset_bytes:r.offset_bytes,length_bytes:r.length_bytes,sha256:r.sha256}:r;
    return reply({structuredContent:r,content:[{type:'text',text:JSON.stringify(summary)}]});
   }
   if(p.params?.name===numericTool.name){
    try{const value={site,...runNumeric(p.params.arguments)};return reply({structuredContent:value,content:[{type:"text",text:JSON.stringify(value)}]});}
    catch(e){return reply({isError:true,structuredContent:{error:e.message},content:[{type:"text",text:"Calculation rejected: "+e.message}]});}
   }
   if(probeTools.some(t=>t.name===p.params?.name)){
    const result=await runProbe(env,p.params.name,p.params.arguments,req);
    return reply({structuredContent:result,content:[{type:'text',text:JSON.stringify(result)}]});
   }
   if(p.params?.name!==tool.name)return fail(-32602,'Unknown tool');
   const r=measure(p.params.arguments,req);
   return reply(r?{structuredContent:r,content:[{type:'text',text:JSON.stringify(r)}]}:{isError:true,content:[{type:'text',text:'Use a supported reaction count.'}]});
  }
  default:return typeof p.method==='string'&&p.method.startsWith('notifications/')?new Response(null,{status:202,headers}):fail(-32601,'Method not found');
 }
}};
