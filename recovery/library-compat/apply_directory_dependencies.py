"""Opt-in read-only dependency directory profile, local source overlay only."""
import argparse
from pathlib import Path

DIR_JS = r'''const l1DirectoryLimit=2*1024*1024;
function l1DirectoryFiles(raw){
 const fail=()=>{throw Error('directory_bundle_format')};
 if(!(raw instanceof Uint8Array)||raw.length<13||raw.length>l1DirectoryLimit||
    new TextDecoder().decode(raw.subarray(0,8))!=='LXDIR001')fail();
 const size=new DataView(raw.buffer,raw.byteOffset,raw.byteLength).getUint32(8);
 if(size<1||size>65536||12+size>raw.length)fail();
 let m;try{m=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw.subarray(12,12+size)))}catch{fail()}
 if(!m||Array.isArray(m)||Object.keys(m).length!==2||m.schema!=='lx.directory/v1'||
    !Array.isArray(m.files)||m.files.length<1||m.files.length>256)fail();
 const leaves=new Set(),dirs=new Set(),result=[];
 let at=12+size,last='';
 for(const f of m.files){
  if(!f||Array.isArray(f)||Object.keys(f).length!==2||typeof f.path!=='string'||
     f.path.length>240||! /^[A-Za-z0-9_.-]+(?:\/[A-Za-z0-9_.-]+)*$/.test(f.path)||
     f.path<=last||!Number.isSafeInteger(f.bytes)||f.bytes<0||f.bytes>1048576||at+f.bytes>raw.length)fail();
  const parts=f.path.split('/');
  if(parts.length>12||parts.some(p=>p==='.'||p==='..'))fail();
  if(! /\.(?:py|txt|json|csv|npy|npz|safetensors|lark|rst|md|toml|yaml|yml|ini|cfg|xml|html|css|svg|png|jpg|jpeg|pyi|typed|dat|tsv|g4|nff|me)$/.test(f.path)&&
     ! /^[A-Za-z0-9_.-]+[.]dist-info\/(?:METADATA|WHEEL)$/.test(f.path))fail();
  if(dirs.has(f.path)||leaves.has(f.path))fail();
  for(let i=1;i<parts.length;i++){
   const prefix=parts.slice(0,i).join('/');
   if(leaves.has(prefix))fail();dirs.add(prefix);
  }
  leaves.add(f.path);if(leaves.size+dirs.size>1024)fail();
  result.push({path:f.path,data:raw.subarray(at,at+f.bytes)});
  at+=f.bytes;last=f.path;
 }
 if(at!==raw.length)fail();
 return result;
}
async function l1LoadDirectory(b,id){
 const o=await b.get('research-runner/v1/datasets/'+id);
 if(!o||!Number.isSafeInteger(o.size)||o.size<13||o.size>l1DirectoryLimit||!o.body)throw Error('directory_bundle_unavailable');
 const bytes=new Uint8Array(o.size),r=o.body.getReader();
 let cursor=0;
 try{for(;;){const {done,value}=await r.read();if(done)break;if(!(value instanceof Uint8Array)||cursor+value.byteLength>bytes.length){await r.cancel();throw Error('directory_bundle_integrity');}bytes.set(value,cursor);cursor+=value.byteLength;}}
 finally{r.releaseLock();}
 if(cursor!==bytes.length||await l1TransferDigest(bytes)!==id)throw Error('directory_bundle_integrity');
 return l1DirectoryFiles(bytes);
}
'''
MOUNT = r'''  if(directoryFiles!==undefined){
   if(workspaceFiles||!Array.isArray(dependencyFiles)||!Array.isArray(directoryFiles)||directoryFiles.length<1||directoryFiles.length>256)
    throw Error('invalid_directory_snapshot');
   const tree=new Map();let bytes=0,nodes=0;
   for(const f of directoryFiles){
    if(typeof f?.path!=='string'||f.path.length>240||! /^[A-Za-z0-9_.-]+(?:\/[A-Za-z0-9_.-]+)*$/.test(f.path)||
       !(f.data instanceof Uint8Array)||f.data.byteLength>1048576)throw Error('invalid_directory_snapshot');
    const parts=f.path.split('/');
    if(parts.length>12||parts.some(p=>p==='.'||p==='..'))throw Error('invalid_directory_snapshot');
    bytes+=f.data.byteLength;if(bytes>2097152)throw Error('invalid_directory_snapshot');
    let node=tree;
    for(const name of parts.slice(0,-1)){
     if(!node.has(name)){node.set(name,new Map());nodes++}
     node=node.get(name);if(!(node instanceof Map))throw Error('invalid_directory_snapshot');
    }
    const leaf=parts.at(-1);if(node.has(leaf))throw Error('invalid_directory_snapshot');
    node.set(leaf,f.data);nodes++;if(nodes>1024)throw Error('invalid_directory_snapshot');
   }
   fds.push(new PreopenDirectory('/lx-deps',entries(tree)));
  }
'''
PATCHES={
"project-bundle.mjs":[
 ("function l1InlineDependencyProgram(count){","function l1InlineDependencyProgram(count,directory=false){"),
 ("sys.path[0:0] = paths\nrunpy.run_path", "sys.path[0:0] = paths"+chr(36)+'''{directory?' + ["/lx-deps"]':''}'''+"\nrunpy.run_path"),
 ("export {l1ProjectEntry,l1ProjectProgram,l1InlineDependencyProgram,l1LoadBundle};",DIR_JS+"export {l1ProjectEntry,l1ProjectProgram,l1InlineDependencyProgram,l1LoadBundle,l1LoadDirectory,l1DirectoryLimit,l1DirectoryFiles};"),
],
"research-runner.mjs":[
 ("l1InlineDependencyProgram,l1LoadBundle} from './project-bundle.mjs';","l1InlineDependencyProgram,l1LoadBundle,l1LoadDirectory,l1DirectoryLimit} from './project-bundle.mjs';"),
 ("Optional inputs.fuel lowers the WASI budget.","Optional inputs.directory_dependency_id selects one verified read-only pure-Python directory snapshot, using one of the three dependency slots. Optional inputs.fuel lowers the WASI budget."),
 ("  ...(wasi&&a.inputs?.dependency_ids?.length?{dependency_ids:a.inputs.dependency_ids}:{}),","  ...(wasi&&a.inputs?.dependency_ids?.length?{dependency_ids:a.inputs.dependency_ids}:{}),\n  ...(wasi&&a.inputs?.directory_dependency_id?{directory_dependency_id:a.inputs.directory_dependency_id}:{}),"),
 ("if(program.language==='site-wasi-python'&&Array.isArray(program.inputs?.dependency_ids)&&program.inputs.dependency_ids.length){\n   const ids=program.inputs.dependency_ids;","if(program.language==='site-wasi-python'&&(program.inputs?.dependency_ids?.length||program.inputs?.directory_dependency_id)){\n   const ids=program.inputs.dependency_ids??[];"),
 ("   program.dependencyBootstrap=l1InlineDependencyProgram(ids.length);","   if(program.inputs.directory_dependency_id)program.directoryFiles=await l1LoadDirectory(b,program.inputs.directory_dependency_id);\n   program.dependencyBootstrap=l1InlineDependencyProgram(ids.length,!!program.directoryFiles);"),
 ("|project_bundle_(unavailable|integrity)|runtime_archive_unavailable","|project_bundle_(unavailable|integrity)|directory_bundle_(unavailable|integrity|format)|runtime_archive_unavailable"),
 ("['fuel','artifact','dependency_ids','retain_result','datasets','artifact_limit'].includes(k)","['fuel','artifact','dependency_ids','directory_dependency_id','retain_result','datasets','artifact_limit'].includes(k)"),
 (" if(opts.datasets!==undefined)return rrNamedInputsError(opts.datasets);"," if(opts.directory_dependency_id!==undefined&&(typeof opts.directory_dependency_id!=='string'||!rrFileHash.test(opts.directory_dependency_id)||\n    (opts.dependency_ids?.length??0)>2||opts.dependency_ids?.includes(opts.directory_dependency_id)))return 'invalid_dependency_ids';\n if(opts.datasets!==undefined)return rrNamedInputsError(opts.datasets);"),
 ("if(a.dependency_id&&opts.dependency_ids?.length)","if(a.dependency_id&&(opts.dependency_ids?.length||opts.directory_dependency_id))"),
 ("    if(a.language==='site-wasi-python'&&a.inputs?.datasets!==undefined){","    if(a.language==='site-wasi-python'&&a.inputs?.directory_dependency_id){\n     const d=await b.head(rrDatasetKey(a.inputs.directory_dependency_id));\n     if(!d||!Number.isSafeInteger(d.size)||d.size<13||d.size>l1DirectoryLimit)return {code:'directory_bundle_unavailable'};\n    }\n    if(a.language==='site-wasi-python'&&a.inputs?.datasets!==undefined){"),
],
"fixtures/site-wasi/site-wasi-runtime.mjs":[
 ("projectFiles,dependencyFiles,dependencyBootstrap,artifact,artifact_limit}={}","projectFiles,dependencyFiles,directoryFiles,dependencyBootstrap,artifact,artifact_limit}={}"),
 ("  if(workspaceFiles){",MOUNT+"  if(workspaceFiles){"),
 ("!Array.isArray(dependencyFiles)||dependencyFiles.length<1||\n      dependencyFiles.length>3", "!Array.isArray(dependencyFiles)||dependencyFiles.length<(directoryFiles===undefined?1:0)||\n      dependencyFiles.length>(directoryFiles===undefined?3:2)"),
],
"worker.mjs":[
 ("dependencyFiles:program.dependencyFiles,dependencyBootstrap:", "dependencyFiles:program.dependencyFiles,directoryFiles:program.directoryFiles,dependencyBootstrap:"),
],
"runner-diagnostics.mjs":[
 ("  named_inputs:{","  directory_dependencies:{input:'inputs.directory_dependency_id',format:'lx.directory/v1',container_bytes:2097152,file_bytes:1048576,file_count:256,node_count:1024,read_only:true,path:'/lx-deps',combined_dependency_slots:3,native_extensions:false},\n  named_inputs:{"),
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
    print("source check passed" if a.check else "local directory candidate patched")
