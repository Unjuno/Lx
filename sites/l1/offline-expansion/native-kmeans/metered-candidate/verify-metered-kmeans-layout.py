"""Read-only binary cross-check; never instantiates or calls the guest."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

meter_path,original_path,final_path=map(Path,sys.argv[1:])
f=runpy.run_path(str(meter_path))
shape,u32=f["shape"],f["u32"]
sha=lambda b:hashlib.sha256(b).hexdigest()
original=memoryview(original_path.read_bytes())
final=memoryview(final_path.read_bytes())
assert sha(original)=="94e4bf9a0bee61247223f275fe922e82684960e23cf5f82fe4b829cf6ed059f6"
assert sha(final)=="0dbcff23143643751e658dc87a10aa9f998667e7c7644a226de20903072a0819"
a,b=shape(original),shape(final)
assert list(a)==list(b) and 12 not in a
before=lambda i:original[slice(*a[i])]
after=lambda i:final[slice(*b[i])]
changes=[i for i in a if before(i)!=after(i)]
assert changes==[3,6,7,10]
mem=before(5)
n,p=u32(mem,0);flags,p=u32(mem,p);init,p=u32(mem,p);limit,p=u32(mem,p)
assert (n,flags,init,limit,p)==(1,1,640,1536,len(mem))
old_exports=f["export_names"](before(7))
new_exports=f["export_names"](after(7))
old_globals,g=f["dec_vector"](before(6))
new_globals,h=f["dec_vector"](after(6))
assert new_exports.pop(b"__l1_remaining")== (3,old_globals) and old_exports==new_exports
assert new_globals==old_globals+1 and h[:len(g)]==g
assert bytes(h[len(g):])==b"\x7f\x01\x41"+f["sleb_pos"](5_000_000)+b"\x0b"
old_count,oldf=f["dec_vector"](before(3))
new_count,newf=f["dec_vector"](after(3))
assert new_count==old_count+1 and newf[:len(oldf)]==oldf
tid,p=u32(newf,len(oldf));assert p==len(newf) and tid==f["find_void_type"](before(1))
imp=f["func_imports"](before(2))
assert imp==43
call=b"\x10"+f["leb"](old_count+imp)
get=b"\x23"+f["leb"](old_globals)
set_=b"\x24"+f["leb"](old_globals)
helper=b"\x00"+get+b"\x45\x04\x40\x00\x0b"+get+b"\x41\x01\x6b"+set_+b"\x0b"
origcode,outputcode=before(10),after(10)
n1,i=u32(origcode,0); n2,j=u32(outputcode,0)
assert n1==old_count==53425 and n2==n1+1
other=0
for _ in range(n1):
    l,i=u32(origcode,i)
    m,j=u32(outputcode,j)
    loc,k=u32(origcode,i)
    for _ in range(loc):
        _,k=u32(origcode,k)
        assert origcode[k] in f["SUPPORTED_VALTYPES"]
        k+=1
    d=k-i
    assert outputcode[j:j+d]==origcode[i:k]
    assert outputcode[j+d:j+d+len(call)]==call
    calls,rem=divmod(m-l,len(call))
    assert calls>=1 and not rem
    other+=calls-1
    assert outputcode[j+m-1]==origcode[i+l-1]==11
    i+=l;j+=m
assert i==len(origcode) and other==96360
length,j=u32(outputcode,j)
assert bytes(outputcode[j:j+length])==helper and j+length==len(outputcode)
print(json.dumps({
    "scope":"statically checked only; no workload",
    "original_sha256":sha(original),"candidate_sha256":sha(final),
    "candidate_bytes":len(final),"changed_section_ids":changes,
    "imports_unchanged":imp,"original_exports_preserved":True,
    "initial_pages":init,"max_pages":limit,"guest_memory_cap_bytes":limit*65536,
    "function_entry_hooks_independently_checked":n1,
    "loop_hook_count_from_body_deltas":other,"meter_helper_bytes_exact":True,
    "fuel_initial_value":5_000_000,"runner_default_fuel_limit_unchanged":650_000_000,
    "guest_instantiated":False,"kmeans_fit_run":False,
},sort_keys=True,indent=2))
