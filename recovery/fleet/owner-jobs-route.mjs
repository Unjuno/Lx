 // Owner-only Sites service API. Dispatch authenticates this HTTP route.
 // MCP has its separate OAuth and remains available without modification.
 if(path==='/api/lx/jobs/v1'){
  if(req.method!=='POST')return json({error:'method_not_allowed'},405);
  if(req.headers.has('Origin')||req.headers.get('content-type')!=='application/vnd.lx.job+json')
   return json({error:'unsupported_service_request'},415);
  let q;try{q=await parse(req,48*1024);}catch(status){return json({error:'invalid_body'},status);}
  const ops=new Set(['runner_capabilities','runner_submit_site_wasi','runner_request_receipt','runner_result','runner_continue']);
  if(!q||typeof q!=='object'||Object.keys(q).some(k=>k!=='name'&&k!=='arguments')||!ops.has(q.name)||!q.arguments||Array.isArray(q.arguments)||typeof q.arguments!=='object')
   return json({error:'unknown_or_invalid_operation'},400);
  try{
   const result=await researchCall(env.PROBE_LOG,q.name,q.arguments,ctx,program=>{
    if(program.language!=='site-wasi-python'||typeof l1LoadWasi==='undefined')throw Error('site_wasi_required');
    return l1LoadWasi().then(m=>m.runWasi(program.code,{...program.inputs,workspaceFiles:program.workspaceFiles,datasetBytes:program.datasetBytes,projectFiles:program.projectFiles,dependencyFiles:program.dependencyFiles,dependencyBootstrap:program.dependencyBootstrap},env.PROBE_LOG));
   });
   return json(result);
  }catch{return json({error:'runner_internal_error'},503);}
 }
