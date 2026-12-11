import {WASI, File, OpenFile, ConsoleStdout, PreopenDirectory, Directory} from './shim/dist/index.js';
const allow=new Set(('args_get args_sizes_get environ_get environ_sizes_get clock_res_get clock_time_get fd_close fd_fdstat_get fd_filestat_get fd_pread fd_prestat_get fd_prestat_dir_name fd_read fd_readdir fd_seek fd_tell fd_write path_filestat_get path_open proc_exit random_get').split(' '));
const deny=new Set(('fd_advise fd_allocate fd_datasync fd_fdstat_set_flags fd_filestat_set_size fd_filestat_set_times fd_pwrite fd_renumber fd_sync path_create_directory path_filestat_set_times path_link path_readlink path_remove_directory path_rename path_symlink path_unlink_file poll_oneoff sched_yield sock_accept sock_recv sock_send sock_shutdown').split(' '));
const notCapable=76;
function collect(limit){
 const data=new Uint8Array(limit);let size=0;
 return {sink:new ConsoleStdout(buffer=>{const n=Math.min(limit-size,buffer.length);if(n>0){data.set(buffer.subarray(0,n),size);size+=n;}}),text:()=>new TextDecoder().decode(data.subarray(0,size)).replace(/\x1b\[[0-9;]*m/g,'')};
}
export function createWasiRunner(compiled,zip,plotAssetBytes,plotAssetTable){
 if(!(plotAssetBytes instanceof Uint8Array)||plotAssetBytes.length>10*1024*1024||!plotAssetTable||Object.keys(plotAssetTable).length!==204)throw Error('invalid_plot_data');
 const assets = new Map();
 let prior = 0;
 for(const [path,[start,size]] of Object.entries(plotAssetTable)){
  const parts=path.split('/');
  if(parts.length>6||parts.some(x=>!x||x==='.'||x==='..'||/[\\\x00-\x1f]/.test(x))||!Number.isSafeInteger(start)||!Number.isSafeInteger(size)||start!==prior||size<0||start+size>plotAssetBytes.byteLength)throw Error('invalid_plot_data');
  prior=start+size;
  let dir=assets;
  for(const part of parts.slice(0,-1)){if(!dir.has(part))dir.set(part,new Map());dir=dir.get(part);if(!(dir instanceof Map))throw Error('invalid_plot_data');}
  if(dir.has(parts.at(-1)))throw Error('invalid_plot_data');
  dir.set(parts.at(-1),plotAssetBytes.subarray(start,prior));
 }
 if (prior!==plotAssetBytes.byteLength || !assets.has('matplotlibrc'))throw Error('invalid_plot_data');
 // Internal, verified storage buffers only. WASI writes and truncate are denied.
 const readonlyView=(data)=>{const f=new File(new ArrayBuffer(0),{readonly:true});f.data=data;return f;};
 const entries=(node)=>[...node].map(([n,k])=>[n,k instanceof Map?new Directory(entries(k)):readonlyView(k)]);

 const imports=WebAssembly.Module.imports(compiled);
 for(const x of imports)if(x.module!=='wasi_snapshot_preview1'||x.kind!=='function'||!allow.has(x.name)&&!deny.has(x.name))throw Error('unexpected_wasi_import');
 return (code,{fuel=650_000_000,workspaceFiles,datasetBytes,projectFiles,artifact}={})=>{
  if(typeof code!=='string'||new TextEncoder().encode(code).length>16*1024||code.includes('\u0000')||!Number.isInteger(fuel)||fuel<1||fuel>650_000_000)throw Error('invalid_wasi_input');
  const out=collect(4000),err=collect(2000);
  const fds=[new OpenFile(new File([], {readonly:true})),out.sink,err.sink,new PreopenDirectory('/usr/local/lib',[
    ['python315.zip',new File(zip.byteOffset===0&&zip.byteLength===zip.buffer.byteLength?zip.buffer:zip,{readonly:true})],
    ['python3.15',new Directory([['lib-dynload',new Directory([])]])]
  ])];
  fds.push(new PreopenDirectory('/mpl-data',entries(assets)),new PreopenDirectory('/mpl-config',[]));
  if(workspaceFiles){
   if(!Array.isArray(workspaceFiles)||workspaceFiles.length>6)throw Error('invalid_workspace_snapshot');
   const encoder=new TextEncoder(), entries=[];
   let bytes=0;
   for(const f of workspaceFiles){
    if(typeof f?.name!=='string'||!/^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$/.test(f.name)||typeof f.content!=='string')throw Error('invalid_workspace_snapshot');
    const data=encoder.encode(f.content);
    bytes+=data.length;
    if(data.length>8192||bytes>48*1024)throw Error('workspace_snapshot_too_large');
    entries.push([f.name,new File(data,{readonly:true})]);
   }
   fds.push(new PreopenDirectory('/work',entries));
  }
  if(datasetBytes!==undefined){
   if(workspaceFiles||!(datasetBytes instanceof Uint8Array)||datasetBytes.byteLength<1||datasetBytes.byteLength>256*1024)throw Error('invalid_dataset_snapshot');
   fds.push(new PreopenDirectory('/work',[['dataset.bin',new File(datasetBytes,{readonly:true})]]));
  }
  if(projectFiles!==undefined){
   if(workspaceFiles||datasetBytes||!Array.isArray(projectFiles)||projectFiles.length<1||projectFiles.length>2)throw Error('invalid_project_snapshot');
   const files=projectFiles.map((f,i)=>{
    if(f?.name!==(i?'dependencies.zip':'project.zip')||!(f.data instanceof Uint8Array)||!f.data.byteLength||f.data.byteLength>256*1024)throw Error('invalid_project_snapshot');
    return [f.name,new File(f.data,{readonly:true})];
   });
   fds.push(new PreopenDirectory('/work',files));
  }
  const env=['PYTHON_COLORS=0','MPLBACKEND=Agg','MPL_IGNORE_SYSTEM_FONTS=1'];
  const optIn=artifact==='png';
  const artifactFd=optIn?fds.length:-1, blob=optIn?new Uint8Array(65536):null;
  let written=0, artifactFailure=null;
  const sink=optIn?new ConsoleStdout(()=>{}):null;
  if(optIn){
   // wasi-libc scans contiguous directory preopens until BADF (8).
   // The artifact handle is never a preopened directory.
   sink.fd_prestat_get=()=>({ret:8});
   fds.push(sink);env.push('L1_ARTIFACT_FD='+artifactFd);
  }
  const wasi=new WASI(['/usr/local/bin/python','-I','-B','-c',code],env,fds,{debug:false});
  const bound=Object.create(null);
  for(const x of imports){
   const fn=wasi.wasiImport[x.name];
   if(allow.has(x.name)&&typeof fn!=='function')throw Error('wasi_import_not_available');
   bound[x.name]=deny.has(x.name)?()=>notCapable:fn;
  }
  if(bound.args_sizes_get){
   // WASI argv sizes are bytes, not JS UTF-16 code units.
   const enc=new TextEncoder();
   const size=wasi.args.reduce((n,a)=>n+enc.encode(a).length+1,0);
   bound.args_sizes_get=(count,bytes)=>{
    const view=new DataView(wasi.inst.exports.memory.buffer);
    view.setUint32(count,wasi.args.length,true);view.setUint32(bytes,size,true);return 0;
   };
  }
  const po=bound.path_open;
  if(po)bound.path_open=(fd,df,p,n,o,base,inherit,flags,outfd)=>(o&13)!==0||(base&(64n|128n|4194304n|8388608n))!==0n?notCapable:po(fd,df,p,n,o,base,inherit,flags,outfd);
  const wr=bound.fd_write;
  if(wr)bound.fd_write=(fd,iovs,count,nwritten)=>{
   if(fd===1||fd===2)return wr(fd,iovs,count,nwritten);
   if(!optIn||fd!==artifactFd||fds[fd]!==sink)return notCapable;
   const data=new Uint8Array(wasi.inst.exports.memory.buffer), view=new DataView(data.buffer);
   iovs>>>=0;count>>>=0;nwritten>>>=0;
   // Inspect all iovecs before copying; avoid the shim's unbounded per-iovec slice.
   if(count>64||iovs+8*count>data.length||nwritten+4>data.length){
    artifactFailure='artifact_invalid_write';return 28;
   }
   const ranges=[];let length=0;
   for(let i=0;i<count;i++){
    const pos=view.getUint32(iovs+8*i,true), n=view.getUint32(iovs+8*i+4,true);
    if(pos+n>data.length){artifactFailure='artifact_invalid_write';return 28;}
    if(written+length+n>blob.length){artifactFailure='artifact_too_large';return 61;}
    ranges.push([pos,n]);length+=n;
   }
   if(artifactFailure)return 28;
   for(const [pos,n] of ranges){blob.set(data.subarray(pos,pos+n),written);written+=n;}
   view.setUint32(nwritten,length,true);
   return 0;
  };
  const instance=new WebAssembly.Instance(compiled,{wasi_snapshot_preview1:bound});
  const remaining=instance.exports.__l1_remaining;
  if(!(remaining instanceof WebAssembly.Global))throw Error('unmetered_wasi_module');
  remaining.value=fuel;
  let exit_code=1,termination=null;
  try{exit_code=wasi.start(instance);}
  catch{termination=remaining.value===0?'fuel_exhausted':'runtime_trap';exit_code=termination==='fuel_exhausted'?124:1;}
  if(artifactFailure&&exit_code===0)exit_code=1;
  return {exit_code,stdout:out.text(),stderr:err.text(),termination,fuel_used:fuel-remaining.value,language:'site-wasi-python',runtime:'site_worker',python_version:'3.15.2',
   ...(optIn&&artifactFailure?{artifact_error:artifactFailure}:optIn&&exit_code===0&&written?{artifact_bytes:blob.subarray(0,written)}:{})};
 };
}
