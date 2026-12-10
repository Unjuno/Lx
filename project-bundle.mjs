import {l1TransferDigest} from './transfer-session.mjs';
const l1ProjectEntry=/^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*){0,9}$/;
const l1BundleLimit=256*1024;
function l1ProjectProgram(project){
 return `import re, runpy, stat, sys, zipfile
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
            if not i.is_dir() and not clean.endswith((".py", ".txt", ".json", ".csv", ".npy", ".npz", ".safetensors")):
                raise ValueError("bundle_file_type")
            total += i.file_size
            if i.file_size > 1048576 or total > 2097152:
                raise ValueError("bundle_expanded_size")
    return used
name = ${JSON.stringify(project.entry_module)}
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
export {l1ProjectEntry,l1ProjectProgram,l1LoadBundle};
