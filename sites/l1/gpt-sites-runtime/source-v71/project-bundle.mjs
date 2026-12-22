import {l1TransferDigest} from './transfer-session.mjs';
const l1ProjectEntry=/^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*){0,9}$/;
const l1BundleLimit=256*1024;
const l1BundleValidator=`import re, runpy, stat, sys, zipfile
def _validate(path):
    used = set()
    total = 0
    with zipfile.ZipFile(path) as z:
        items = z.infolist()
        if len(items) > 128: raise ValueError("bundle_file_count")
        for i in items:
            n = i.orig_filename
            typ = stat.S_IFMT(i.external_attr >> 16)
            if len(n) > 240 or not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*/?", n):
                raise ValueError("bundle_invalid_path")
            clean = n.rstrip("/")
            if clean in used or any(x in ("", ".", "..") for x in clean.split("/")):
                raise ValueError("bundle_duplicate_or_traversal")
            used.add(clean)
            if typ not in (0, stat.S_IFREG, stat.S_IFDIR) or i.flag_bits & 1:
                raise ValueError("bundle_special_or_encrypted")
            if i.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                raise ValueError("bundle_compression")
            resource = clean.endswith((".py", ".txt", ".json", ".csv", ".npy", ".npz", ".safetensors", ".lark", ".rst", ".md", ".toml", ".yaml", ".yml", ".ini", ".cfg", ".xml", ".html", ".css", ".svg", ".png", ".jpg", ".jpeg", ".pyi", ".typed"))
            metadata = re.fullmatch(r"[A-Za-z0-9_.-]+[.]dist-info/(?:METADATA|WHEEL)", clean)
            if not i.is_dir() and not (resource or metadata):
                raise ValueError("bundle_file_type")
            total += i.file_size
            if i.file_size > 1048576 or total > 2097152:
                raise ValueError("bundle_expanded_size")
    return used
`;
function l1ProjectProgram(project){
 return `${l1BundleValidator}name = ${JSON.stringify(project.entry_module)}
root = "/work/project.zip"
entries = _validate(root)
if name.replace(".", "/") + ".py" not in entries:
    raise ValueError("bundle_entry_not_found")
${project.dependency_id?'_validate("/work/dependencies.zip")\nsys.path.insert(0, "/work/dependencies.zip")':''}
sys.path.insert(0, root)
sys.argv = [name] + ${JSON.stringify(project.argv)}
runpy.run_module(name, run_name="__main__", alter_sys=True)
`;
}
function l1InlineDependencyProgram(count,directory=false){
 const paths=Array.from({length:count},(_,i)=>`/work/dependency-${i}.zip`);
 return `${l1BundleValidator}paths = ${JSON.stringify(paths)}
for _archive in paths:
    _validate(_archive)
sys.path[0:0] = paths${directory?' + ["/lx-deps"]':''}
runpy.run_path("/work/experiment.py", run_name="__main__")
`;
}
async function l1LoadBundle(b,id){
 const o=await b.get('research-runner/v1/datasets/'+id);
 if(!o||!Number.isSafeInteger(o.size)||o.size<1||o.size>l1BundleLimit)throw Error('project_bundle_unavailable');
 const bytes=new Uint8Array(o.size),r=o.body.getReader();
 let cursor=0;
 try{for(;;){const {done,value}=await r.read();if(done)break;if(cursor+value.byteLength>bytes.length){await r.cancel();throw Error('project_bundle_integrity');}bytes.set(value,cursor);cursor+=value.byteLength;}}
 finally{r.releaseLock();}
 if(cursor!==bytes.length||await l1TransferDigest(bytes)!==id)throw Error('project_bundle_integrity');
 return bytes;
}
const l1DirectoryLimit=2*1024*1024;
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
export {l1ProjectEntry,l1ProjectProgram,l1InlineDependencyProgram,l1LoadBundle,l1LoadDirectory,l1DirectoryLimit,l1DirectoryFiles};
