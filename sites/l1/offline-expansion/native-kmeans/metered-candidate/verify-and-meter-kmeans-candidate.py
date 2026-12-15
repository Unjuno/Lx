"""Gate assembly on the accepted reference; verify candidate without executing it."""
import argparse
import hashlib
import json
from pathlib import Path
import resource
import runpy
import subprocess

sha=lambda b:hashlib.sha256(b).hexdigest()
REF_METERED = "03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652"


def read_bound(path):
    if path.stat().st_size>70*2**20: raise ValueError("unexpected module size")
    return path.read_bytes()


def main():
    p=argparse.ArgumentParser()
    for n in ("meter","objdump","validator","reference","reference_binary_output","stripped_candidate","output","reference_evidence"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    f=runpy.run_path(str(a.meter))
    shape,u32,pname=f["shape"],f["u32"],f["pname"]
    generated=read_bound(a.reference_binary_output)
    official=read_bound(a.reference)
    assert sha(official)==REF_METERED
    assert sha(generated)=="8407ca7ca4ac795e08f002f99cc176728225dfb6060d7af69de493c9e1395489"
    g,ref=shape(memoryview(generated)),shape(memoryview(official))
    assert set(g)==set(ref)|{12}
    assert all(generated[slice(*g[s])]==official[slice(*ref[s])] for s in ref)
    old_count,b=u32(generated,g[12][0])
    ref_count,_=u32(official,ref[11][0])
    assert old_count==ref_count==19408 and b==g[12][1]
    # Original WABT text roundtrip removes this redundant DataCount section.
    # Only reference comparison discards its five bytes; candidate transformation does not.
    prev=max(end for start,end in g.values() if end<=g[12][0])
    assert g[12][1]-prev==5 and generated[prev]==12
    assert generated[:prev]+generated[g[12][1]:]==official
    a.reference_evidence.write_text(json.dumps({
       "comparison":"all section payloads identical except redundant DataCount",
       "whole_file_byte_equal_after_dropping_reference_only_datacount":True,
       "excluded_section_id":12,"excluded_section_bytes":5,"reference_data_segments":ref_count,
       "reference_sha256":REF_METERED,"binary_reference_with_datacount_sha256":sha(generated),
       "validated_exec_sections_identical":True,"reference_functions":36911,"reference_loops":82242,
    },indent=2)+"\n")
    del generated,official,g,ref

    subprocess.run([a.validator,"--enable-all",a.stripped_candidate],check=True)
    rec=f["transform"](a.stripped_candidate,a.output,a.objdump)
    assert rec["function_hooks"]==53425 and rec["loop_hooks"]==96360
    subprocess.run([a.validator,"--enable-all",a.output],check=True)
    orig=memoryview(read_bound(a.stripped_candidate)); result=memoryview(read_bound(a.output))
    s,t=shape(orig),shape(result)
    assert list(s)==list(t) and 12 not in s
    changed=[i for i in s if orig[slice(*s[i])]!=result[slice(*t[i])]]
    assert changed==[3,6,7,10]
    memory=orig[slice(*s[5])]
    n,p=u32(memory,0); flags,p=u32(memory,p); initial,p=u32(memory,p); maximum,p=u32(memory,p)
    assert (n,flags,initial,maximum,p)==(1,1,640,1536,len(memory))
    before=f["export_names"](orig[slice(*s[7])])
    after=f["export_names"](result[slice(*t[7])])
    assert after.pop(b"__l1_remaining")== (3,rec["fuel_global"]) and before==after
    types,old_func=f["dec_vector"](orig[slice(*s[3])])
    after_types,new_func=f["dec_vector"](result[slice(*t[3])])
    assert after_types==types+1 and new_func[:len(old_func)]==old_func
    meter_type,end=u32(new_func,len(old_func)); assert end==len(new_func) and meter_type==rec["helper_type"]
    old_g_n,old_g=f["dec_vector"](orig[slice(*s[6])])
    new_g_n,new_g=f["dec_vector"](result[slice(*t[6])])
    assert new_g_n==old_g_n+1 and new_g[:len(old_g)]==old_g
    assert bytes(new_g[len(old_g):])==b"\x7f\x01\x41"+f["sleb_pos"](5_000_000)+b"\x0b"
    rsrc=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    rchild=int(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    rec.update({"guest_executed":False,"wabt_validated":True,"memory_initial_pages":640,"memory_max_pages":1536,
       "guest_memory_max_bytes":100663296,"changed_sections":changed,"preserved_original_exports":True,
       "observed_parent_peak_rss_kib":rsrc,"max_child_peak_rss_kib":rchild,
       "sum_of_parent_and_max_child_peaks_kib":rsrc+rchild,
       "scope":"isolated executable metered WASI binary; no KMeans fit or production deployment"})
    print(json.dumps(rec,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
