"""Local candidate overlay: use existing pinned dependency ZIPs with a dataset range.

No change to canonical v68, storage paths, job IDs, limits or WASI permissions.
"""
import argparse
from pathlib import Path

OLD_TOOL = "No other dataset bytes are loaded.',rrSchema({request_id:{type:'string',pattern:rrreq.source},code:rrWasiCode,dataset_id:rrHashField,offset:{type:'integer',minimum:0},length:{type:'integer',minimum:1,maximum:rrDatasetRangeMax}}"
NEW_TOOL = "No other dataset bytes are loaded. Optional inputs.dependency_ids selects up to three pinned ZIPs; fuel and PNG artifact options match inline WASI.',rrSchema({request_id:{type:'string',pattern:rrreq.source},code:rrWasiCode,dataset_id:rrHashField,offset:{type:'integer',minimum:0},length:{type:'integer',minimum:1,maximum:rrDatasetRangeMax},inputs:rrinputs}"
OLD_OPTS = """    if(Object.keys(opts).some(k=>!['fuel','artifact','dependency_ids'].includes(k))||opts.artifact!==undefined&&opts.artifact!=='png'||opts.fuel!==undefined&&(!Number.isInteger(opts.fuel)||opts.fuel<1||opts.fuel>650000000))return {code:'invalid_input'};
    if(opts.dependency_ids!==undefined&&(!Array.isArray(opts.dependency_ids)||opts.dependency_ids.length>3||
       new Set(opts.dependency_ids).size!==opts.dependency_ids.length||
       opts.dependency_ids.some(id=>typeof id!=='string'||!rrFileHash.test(id))))return {code:'invalid_dependency_ids'};"""
NEW_OPTS = """    const invalid=rrWasiOptionsError(opts);if(invalid)return {code:invalid};"""
OLD_HELPER = "export async function researchCall(b,name,a,ctx,sitePython){"
NEW_HELPER = """function rrWasiOptionsError(opts){
 if(!opts||typeof opts!=='object'||Array.isArray(opts)||
    Object.keys(opts).some(k=>!['fuel','artifact','dependency_ids'].includes(k))||
    opts.artifact!==undefined&&opts.artifact!=='png'||
    opts.fuel!==undefined&&(!Number.isInteger(opts.fuel)||opts.fuel<1||opts.fuel>650000000))return 'invalid_input';
 if(opts.dependency_ids!==undefined&&(!Array.isArray(opts.dependency_ids)||opts.dependency_ids.length>3||
    new Set(opts.dependency_ids).size!==opts.dependency_ids.length||
    opts.dependency_ids.some(id=>typeof id!=='string'||!rrFileHash.test(id))))return 'invalid_dependency_ids';
 return null;
}
""" + OLD_HELPER
OLD_DATASET = """   if(Object.keys(a).some(k=>!['request_id','code','dataset_id','offset','length'].includes(k))||typeof a.dataset_id!=='string'||!rrFileHash.test(a.dataset_id))return {code:'invalid_input'};"""
NEW_DATASET = """   if(Object.keys(a).some(k=>!['request_id','code','dataset_id','offset','length','inputs'].includes(k))||typeof a.dataset_id!=='string'||!rrFileHash.test(a.dataset_id))return {code:'invalid_input'};
   const opts=a.inputs===undefined?{}:a.inputs;
   const invalid=rrWasiOptionsError(opts);if(invalid)return {code:invalid};"""
OLD_SUBMIT = """   dataset={id:a.dataset_id,offset:a.offset,length:a.length};
   a={request_id:a.request_id,code:a.code,language:'site-wasi-python'};"""
NEW_SUBMIT = """   dataset={id:a.dataset_id,offset:a.offset,length:a.length};
   a={request_id:a.request_id,code:a.code,inputs:opts,language:'site-wasi-python'};"""
OLD_MOUNT = "   fds.push(new PreopenDirectory('/work',[['dataset.bin',new File(datasetBytes,{readonly:true})]]));"
NEW_MOUNT = "   if(dependencyFiles===undefined)fds.push(new PreopenDirectory('/work',[['dataset.bin',new File(datasetBytes,{readonly:true})]]));"
OLD_CONFLICT = "if(workspaceFiles||datasetBytes||projectFiles||!Array.isArray(dependencyFiles)"
NEW_CONFLICT = "if(workspaceFiles||projectFiles||!Array.isArray(dependencyFiles)"
OLD_ENTRY = "   entries.push(['experiment.py',new File(new TextEncoder().encode(code),{readonly:true})]);"
NEW_ENTRY = """   if(datasetBytes!==undefined)entries.push(['dataset.bin',new File(datasetBytes,{readonly:true})]);
""" + OLD_ENTRY
OLD_CAP = "  bundle_resource_profile:'resources',"
NEW_CAP = OLD_CAP + "\n  dataset_dependencies:{tool:'runner_dataset_run',input:'inputs.dependency_ids',guest_range_bytes:262144,read_only:true,artifact:'png'},"

PATCHES = {
 "research-runner.mjs": [(OLD_TOOL,NEW_TOOL),(OLD_HELPER,NEW_HELPER),(OLD_DATASET,NEW_DATASET),(OLD_SUBMIT,NEW_SUBMIT),(OLD_OPTS,NEW_OPTS)],
 "fixtures/site-wasi/site-wasi-runtime.mjs": [(OLD_MOUNT,NEW_MOUNT),(OLD_CONFLICT,NEW_CONFLICT),(OLD_ENTRY,NEW_ENTRY)],
 "runner-diagnostics.mjs": [(OLD_CAP,NEW_CAP)],
}

def apply(root, check=False):
    root=Path(root)
    changes=[]
    for name, replacements in PATCHES.items():
        path=root/name
        src=path.read_text(encoding="utf-8")
        for old,new in replacements:
            if src.count(old)!=1 or new in src:
                raise ValueError("unexpected source or already applied: "+name)
            src=src.replace(old,new,1)
        changes.append((path,src))
    if not check:
        for path,src in changes:
            path.write_text(src,encoding="utf-8")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("restored_directory",type=Path)
    p.add_argument("--check",action="store_true")
    a=p.parse_args()
    apply(a.restored_directory,a.check)
    print("dataset dependency source check passed" if a.check else "dataset dependency candidate patched; local build required")
