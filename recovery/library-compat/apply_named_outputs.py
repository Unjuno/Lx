"""Opt-in named binary outputs, local candidate only.

Up to four required nonempty streams. Preserve legacy PNG/binary contracts,
no filesystem write permission, one active job, no new network routes.
"""
import argparse
from pathlib import Path

VALIDATE = r'''function rrOutputsError(outputs){
 if(!Array.isArray(outputs)||outputs.length<1||outputs.length>4)return 'invalid_outputs';
 let total=0;const names=new Set();
 for(const f of outputs){
  if(!f||typeof f!=='object'||Array.isArray(f)||Object.keys(f).length!==2||
     typeof f.name!=='string'||!/^[a-z0-9][a-z0-9_-]{0,31}$/.test(f.name)||names.has(f.name)||
     !Number.isSafeInteger(f.max_bytes)||f.max_bytes<1||f.max_bytes>rrBinaryMax)return 'invalid_outputs';
  total+=f.max_bytes;names.add(f.name);
 }
 return total>1048576?'invalid_outputs':null;
}
'''
STORE = r'''   if(!error&&program.inputs?.outputs!==undefined&&program.language==='site-wasi-python'){
    const specs=program.inputs.outputs;
    if(rrOutputsError(specs)||!Array.isArray(output_bytes)||output_bytes.length!==specs.length||
       output_bytes.some((x,i)=>x?.name!==specs[i].name||!(x.data instanceof Uint8Array)||!x.data.length||x.data.length>specs[i].max_bytes)){
     error='artifact_missing_or_invalid';
    }else{
     const items=[];
     for(let i=0;i<specs.length;i++){
      const saved=await rrStoreBinary(b,output_bytes[i].data,specs[i].max_bytes);
      if(saved.error){error=saved.error;break;}
      items.push({name:specs[i].name,...saved.binary_artifact});
     }
     if(!error)result.binary_outputs=items;
    }
   }
'''
SINKS = r'''  const outputSpecs=outputs===undefined?[]:outputs;
  if(outputs!==undefined){
   if(artifact!==undefined||artifact_limit!==undefined||!Array.isArray(outputs)||outputs.length<1||outputs.length>4)throw Error('invalid_outputs');
   const names=new Set();let total=0;
   for(const item of outputs){
    if(!item||Object.keys(item).length!==2||typeof item.name!=='string'||!/^[a-z0-9][a-z0-9_-]{0,31}$/.test(item.name)||
       names.has(item.name)||!Number.isSafeInteger(item.max_bytes)||item.max_bytes<1||item.max_bytes>262144)throw Error('invalid_outputs');
    names.add(item.name);total+=item.max_bytes;
   }
   if(total>1048576)throw Error('invalid_outputs');
  }
  const namedSinks=new Map(),outputFds=Object.create(null);
  for(const item of outputSpecs){
   const fd=fds.length,handle=new ConsoleStdout(()=>{});
   handle.fd_prestat_get=()=>({ret:8});fds.push(handle);
   namedSinks.set(fd,{name:item.name,sink:handle,blob:new Uint8Array(item.max_bytes),written:0});
   outputFds[item.name]=fd;
  }
  if(outputSpecs.length)env.push('L1_OUTPUT_FDS='+JSON.stringify(outputFds));
'''
PATCHES={
 "research-runner.mjs":[
  ("Set inputs.artifact to png or binary (default 64 KiB; binary inputs.artifact_limit up to 262144 bytes).", "Set inputs.artifact to png or binary (default 64 KiB; binary inputs.artifact_limit up to 262144 bytes), or inputs.outputs for up to four required named binary streams (max 262144 bytes each, aggregate 1 MiB; L1_OUTPUT_FDS JSON)."),
  (" rrTool('runner_continue',"," rrTool('runner_output_read','Read up to 8192 bytes of a completed named binary output by job ID and name. Verify returned hashes; no job starts.',rrSchema({job_id:rrJobId,name:{type:'string',pattern:'^[a-z0-9][a-z0-9_-]{0,31}$'},offset:{type:'integer',minimum:0},length:{type:'integer',minimum:1,maximum:8192}},['job_id','name','offset','length']),true),\n rrTool('runner_continue',"),
  ("  ...(wasi&&a.inputs?.artifact==='binary'?{artifact:{mime_type:'application/octet-stream',max_bytes:a.inputs.artifact_limit??65536}}:{}),","  ...(wasi&&a.inputs?.artifact==='binary'?{artifact:{mime_type:'application/octet-stream',max_bytes:a.inputs.artifact_limit??65536}}:{}),\n  ...(wasi&&a.inputs?.outputs?{outputs:a.inputs.outputs.map(x=>({name:x.name,mime_type:'application/octet-stream',max_bytes:x.max_bytes}))}:{}),"),
  ("async function rrReadBinary(b,j,offset,length){\n if(!j)return {code:'unknown_job'};\n const m=j.result?.binary_artifact;","async function rrReadBinary(b,j,offset,length,name){\n if(!j)return {code:'unknown_job'};\n const named=name!==undefined;\n const m=named?j.result?.binary_outputs?.find(x=>x.name===name):j.result?.binary_artifact;\n const limit=named?j.execution_manifest?.outputs?.find(x=>x.name===name)?.max_bytes:(j.execution_manifest?.artifact?.max_bytes??65536);\n if(!Number.isSafeInteger(limit)||limit<1||limit>rrBinaryMax)return {code:'artifact_unavailable'};"),
  ("m.bytes>(j.execution_manifest?.artifact?.max_bytes??65536)","m.bytes>limit"),
  ("JSON.stringify(r.outcome?.result?.binary_artifact)!==JSON.stringify(m)","JSON.stringify(named?r.outcome?.result?.binary_outputs?.find(x=>x.name===name):r.outcome?.result?.binary_artifact)!==JSON.stringify(m)"),
  ("   const {artifact_bytes,artifact_error,...result}=ran;","   const {artifact_bytes,artifact_error,output_bytes,...result}=ran;"),
  ("   let error=result.exit_code===0?null:(artifact_error||result.termination||result.stderr||'site_python_error');","   let error=artifact_error||(result.exit_code===0?null:(result.termination||result.stderr||'site_python_error'));"),
  ("   outcome={state:error?'failed':'succeeded',result,...(error?{error}:{})};",STORE+"   outcome={state:error?'failed':'succeeded',result,...(error?{error}:{})};"),
  ("function rrWasiOptionsError(opts){",VALIDATE+"function rrWasiOptionsError(opts){"),
  ("'datasets','artifact_limit'].includes(k)","'datasets','artifact_limit','outputs'].includes(k)"),
  (" if(opts.datasets!==undefined)return rrNamedInputsError(opts.datasets);"," if(opts.outputs!==undefined&&(opts.artifact!==undefined||opts.artifact_limit!==undefined||rrOutputsError(opts.outputs)))return 'invalid_outputs';\n if(opts.datasets!==undefined)return rrNamedInputsError(opts.datasets);"),
  ("  if(name==='runner_binary_read'){\n   if(Object.keys(a).some(k=>!['job_id','offset','length'].includes(k))", "  if(name==='runner_binary_read'||name==='runner_output_read'){\n   const named=name==='runner_output_read';\n   if(named&&(typeof a.name!=='string'||!/^[a-z0-9][a-z0-9_-]{0,31}$/.test(a.name)))return {code:'invalid_artifact_range'};\n   if(Object.keys(a).some(k=>!(named?['job_id','name','offset','length']:['job_id','offset','length']).includes(k))"),
  ("  if(name==='runner_binary_read')return await rrReadBinary(b,j,a.offset,a.length);","  if(name==='runner_binary_read'||name==='runner_output_read')return await rrReadBinary(b,j,a.offset,a.length,name==='runner_output_read'?a.name:undefined);"),
 ],
 "fixtures/site-wasi/site-wasi-runtime.mjs":[
  ("artifact,artifact_limit}={})","artifact,artifact_limit,outputs}={})"),
  ("  const wasi=new WASI(",SINKS+"  const wasi=new WASI("),
  ("   if(!optIn||fd!==artifactFd||fds[fd]!==sink)return notCapable;","   const target=namedSinks.get(fd);\n   if(target?fds[fd]!==target.sink:(!optIn||fd!==artifactFd||fds[fd]!==sink))return notCapable;\n   const dest=target?target.blob:blob, prior=target?target.written:written;"),
  ("if(written+length+n>blob.length)","if(prior+length+n>dest.length)"),
  ("   for(const [pos,n] of ranges){blob.set(data.subarray(pos,pos+n),written);written+=n;}","   let cursor=prior;\n   for(const [pos,n] of ranges){dest.set(data.subarray(pos,pos+n),cursor);cursor+=n;}\n   if(target)target.written=cursor;else written=cursor;"),
  ("  if(artifactFailure&&exit_code===0)exit_code=1;","  if(!artifactFailure&&exit_code===0&&outputSpecs.length&&[...namedSinks.values()].some(x=>!x.written))artifactFailure='artifact_missing_or_invalid';\n  if(artifactFailure&&exit_code===0)exit_code=1;"),
  ("...(optIn&&artifactFailure?{artifact_error:artifactFailure}:optIn&&exit_code===0&&written?{artifact_bytes:blob.subarray(0,written)}:{})","...((optIn||outputSpecs.length)&&artifactFailure?{artifact_error:artifactFailure}:optIn&&exit_code===0&&written?{artifact_bytes:blob.subarray(0,written)}:outputSpecs.length&&exit_code===0?{output_bytes:[...namedSinks.values()].map(x=>({name:x.name,data:x.blob.subarray(0,x.written)}))}:{})"),
 ],
 "runner-diagnostics.mjs":[
  ("  binary_output_limit:{","  named_outputs:{input:'inputs.outputs',count:4,max_bytes_each:262144,max_total_bytes:1048576,guest_fd_env:'L1_OUTPUT_FDS',read_tool:'runner_output_read',read_range_bytes:8192,all_required:true,legacy_artifact_exclusive:true,content_addressed_dataset:true},\n  binary_output_limit:{"),
 ],
}
def apply(root,check=False):
    root=Path(root);changes=[]
    for name,pairs in PATCHES.items():
        path=root/name;src=path.read_text(encoding="utf-8")
        for old,new in pairs:
            if src.count(old)!=1 or new in src:
                raise ValueError(f"unexpected source or already applied: {name}: {old[:100]}")
            src=src.replace(old,new,1)
        changes.append((path,src))
    if not check:
        for path,src in changes:path.write_text(src,encoding="utf-8")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("restored_directory",type=Path);p.add_argument("--check",action="store_true")
    a=p.parse_args();apply(a.restored_directory,a.check)
    print("source check passed" if a.check else "local named-output candidate patched")
