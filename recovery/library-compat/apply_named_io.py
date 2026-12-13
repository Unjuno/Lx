"""Opt-in local multi-input and larger binary output overlay.

No live access. Apply after build-general-candidate.sh in a disposable restore.
Preserve legacy single dataset, default 64 KiB output, PNG and request ledger.
"""
import argparse
from pathlib import Path

VALIDATE = """function rrNamedInputsError(files){
 if(!Array.isArray(files)||files.length<1||files.length>4)return 'invalid_named_inputs';
 const names=new Set();
 for(const f of files){
  if(!f||typeof f!=='object'||Array.isArray(f)||Object.keys(f).some(k=>!['name','dataset_id','offset','length','sha256'].includes(k))||
     typeof f.name!=='string'||!/^[a-z0-9][a-z0-9_-]{0,31}$/.test(f.name)||names.has(f.name)||
     typeof f.dataset_id!=='string'||!rrFileHash.test(f.dataset_id)||typeof f.sha256!=='string'||!rrFileHash.test(f.sha256)||
     !Number.isSafeInteger(f.offset)||f.offset<0||!Number.isSafeInteger(f.length)||f.length<1||f.length>rrDatasetRangeMax||
     !Number.isSafeInteger(f.offset+f.length))return 'invalid_named_inputs';
  names.add(f.name);
 }
 return null;
}
"""
LOAD = """  if(program.language==='site-wasi-python'&&program.inputs?.datasets!==undefined){
   const refs=program.inputs.datasets;
   if(rrNamedInputsError(refs)||program.dataset||program.workspaceFiles)throw Error('invalid_named_inputs');
   program.datasetFiles=[];
   for(const f of refs){
    const bytes=await l1DatasetRange(b,f.dataset_id,f.offset,f.length);
    if(!bytes||bytes.byteLength!==f.length||await rrDatasetHash(bytes)!==f.sha256)throw Error('dataset_range_mismatch');
    program.datasetFiles.push({name:f.name,data:bytes});
   }
  }
"""
ADMISSION = """    if(a.language==='site-wasi-python'&&a.inputs?.datasets!==undefined){
     for(const f of a.inputs.datasets){
      const size=await l1DatasetSize(b,f.dataset_id);
      if(!Number.isSafeInteger(size)||size<1)return {code:'dataset_not_found',input_name:f.name};
      if(f.offset>size-f.length)return {code:'invalid_dataset_range',input_name:f.name};
     }
    }
"""
MOUNT = """  let namedEntries=[];
  if(datasetFiles!==undefined){
   if(workspaceFiles||datasetBytes!==undefined||!Array.isArray(datasetFiles)||datasetFiles.length<1||datasetFiles.length>4)
    throw Error('invalid_named_inputs');
   const names=new Set();
   namedEntries=datasetFiles.map(f=>{
    if(typeof f?.name!=='string'||!/^[a-z0-9][a-z0-9_-]{0,31}$/.test(f.name)||names.has(f.name)||
       !(f.data instanceof Uint8Array)||f.data.byteLength<1||f.data.byteLength>256*1024)
     throw Error('invalid_named_inputs');
    names.add(f.name);
    return ['input-'+f.name+'.bin',new File(f.data,{readonly:true})];
   });
   if(projectFiles===undefined&&dependencyFiles===undefined)fds.push(new PreopenDirectory('/work',namedEntries));
  }
"""
PATCHES={
 "research-runner.mjs":[
  ("Set inputs.artifact to png or binary for one bounded 64 KiB output;", "Set inputs.artifact to png or binary (default 64 KiB; binary inputs.artifact_limit up to 262144 bytes). Optional inputs.datasets selects up to four hash-verified named ranges at /work/input-NAME.bin;"),
  ("plus an optional read-only dataset range. Each ZIP at most 256 KiB.", "plus an optional read-only dataset range or inputs.datasets (up to four named ranges). Each ZIP at most 256 KiB."),
  ("...(wasi&&a.inputs?.artifact==='binary'?{artifact:{mime_type:'application/octet-stream',max_bytes:65536}}:{}),", "...(wasi&&a.inputs?.artifact==='binary'?{artifact:{mime_type:'application/octet-stream',max_bytes:a.inputs.artifact_limit??65536}}:{}),"),
  ("  ...(dataset?{dataset:{dataset_id:dataset.id,offset_bytes:dataset.offset,length_bytes:dataset.length}}:{}),", "  ...(dataset?{dataset:{dataset_id:dataset.id,offset_bytes:dataset.offset,length_bytes:dataset.length}}:{}),\n  ...(wasi&&a.inputs?.datasets?{datasets:a.inputs.datasets.map(f=>({name:f.name,dataset_id:f.dataset_id,offset_bytes:f.offset,length_bytes:f.length,sha256:f.sha256}))}:{}),"),
  ("async function rrStoreBinary(b,data){\n if(!(data instanceof Uint8Array)||!data.length||data.length>rrArtifactMax)", "const rrBinaryMax=262144;\nasync function rrStoreBinary(b,data,limit=65536){\n if(!Number.isSafeInteger(limit)||limit<1||limit>rrBinaryMax||!(data instanceof Uint8Array)||!data.length||data.length>limit)"),
  ("!Number.isSafeInteger(m.bytes)||m.bytes<1||m.bytes>rrArtifactMax)return {code:'artifact_unavailable'};", "!Number.isSafeInteger(m.bytes)||m.bytes<1||m.bytes>rrBinaryMax||m.bytes>(j.execution_manifest?.artifact?.max_bytes??65536))return {code:'artifact_unavailable'};"),
  ("   program.datasetBytes=bytes;\n  }\n  if(['site-python'", "   program.datasetBytes=bytes;\n  }\n"+LOAD+"  if(['site-python'"),
  ("await rrStoreBinary(b,artifact_bytes):await rrStoreArtifact", "await rrStoreBinary(b,artifact_bytes,program.inputs.artifact_limit??65536):await rrStoreArtifact"),
  ("function rrWasiOptionsError(opts){", VALIDATE+"function rrWasiOptionsError(opts){"),
  ("['fuel','artifact','dependency_ids','retain_result'].includes(k)", "['fuel','artifact','dependency_ids','retain_result','datasets','artifact_limit'].includes(k)"),
  ("    opts.artifact!==undefined&&!['png','binary'].includes(opts.artifact)||", "    opts.artifact!==undefined&&!['png','binary'].includes(opts.artifact)||\n    opts.artifact_limit!==undefined&&(opts.artifact!=='binary'||!Number.isSafeInteger(opts.artifact_limit)||opts.artifact_limit<1||opts.artifact_limit>rrBinaryMax)||"),
  ("    opts.dependency_ids.some(id=>typeof id!=='string'||!rrFileHash.test(id))))return 'invalid_dependency_ids';\n return null;", "    opts.dependency_ids.some(id=>typeof id!=='string'||!rrFileHash.test(id))))return 'invalid_dependency_ids';\n if(opts.datasets!==undefined)return rrNamedInputsError(opts.datasets);\n return null;"),
  ("   const payload=JSON.stringify({code:a.code,inputs:a.inputs??{},", "   if(a.language==='site-wasi-python'){\n    const invalid=rrWasiOptionsError(a.inputs??{});if(invalid)return {code:invalid};\n    if(a.inputs?.datasets!==undefined&&(dataset||workspaceFiles))return {code:'invalid_named_inputs'};\n   }\n   const payload=JSON.stringify({code:a.code,inputs:a.inputs??{},"),
  ("    const execution_manifest=await rrExecManifest(a,versions,dataset,fingerprint,project);", ADMISSION+"    const execution_manifest=await rrExecManifest(a,versions,dataset,fingerprint,project);"),
 ],
 "fixtures/site-wasi/site-wasi-runtime.mjs":[
  ("workspaceFiles,datasetBytes,projectFiles,dependencyFiles,dependencyBootstrap,artifact}={}", "workspaceFiles,datasetBytes,datasetFiles,projectFiles,dependencyFiles,dependencyBootstrap,artifact,artifact_limit}={}"),
  ("  let projectEntries=[];", MOUNT+"  let projectEntries=[];"),
  ("    fds.push(new PreopenDirectory('/work',files));\n   }", "    files.push(...namedEntries);\n    fds.push(new PreopenDirectory('/work',files));\n   }"),
  ("   entries.push(...projectEntries);", "   entries.push(...projectEntries,...namedEntries);"),
  ("  const artifactFd=optIn?fds.length:-1, blob=optIn?new Uint8Array(65536):null;", "  if(artifact_limit!==undefined&&(artifact!=='binary'||!Number.isSafeInteger(artifact_limit)||artifact_limit<1||artifact_limit>262144))throw Error('invalid_artifact_limit');\n  const artifactFd=optIn?fds.length:-1, blob=optIn?new Uint8Array(artifact==='binary'?(artifact_limit??65536):65536):null;"),
 ],
 "worker.mjs":[
  ("datasetBytes:program.datasetBytes,projectFiles:", "datasetBytes:program.datasetBytes,datasetFiles:program.datasetFiles,projectFiles:"),
 ],
 "runner-diagnostics.mjs":[
  ("  raw_transfer:{", "  named_inputs:{input:'inputs.datasets',count:4,range_bytes_each:262144,total_bytes:1048576,range_sha256_required:true,path:'/work/input-NAME.bin',read_only:true,legacy_dataset_exclusive:true},\n  binary_output_limit:{input:'inputs.artifact_limit',requires:'artifact=binary',default_bytes:65536,max_bytes:262144,png_unchanged:true},\n  raw_transfer:{"),
 ],
}
def apply(root,check=False):
    root=Path(root); changes=[]
    for name,pairs in PATCHES.items():
        path=root/name; src=path.read_text(encoding="utf-8")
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
    print("source check passed" if a.check else "local named I/O candidate patched")
