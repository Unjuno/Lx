#!/usr/bin/env python3
"""Build deterministic guest ZIP from pinned archived LX + unmodified SciPy LP closure."""
from copy import copy
import gzip
import hashlib
import io
import json
from pathlib import Path
import stat
import sys
import tarfile
import zipfile
import zlib

P, O = map(lambda x: Path(x).resolve(strict=True), sys.argv[1:])
base = P.parent/".sites-checkout/fixtures/site-wasi/research-integrated.zip.gz"
src = P/"upstream-src/downloads/scipy-1.18.1.tar.gz"
def sha(x): return hashlib.sha256(x).hexdigest()
def pin(path, expected):
    with open(path,"rb") as f: h=hashlib.file_digest(f,"sha256").hexdigest()
    assert h==expected,(path,h,expected)
assert O.name=="lx-linprog-link-v2-20261215"
pin(src,"52c4b7422442aba924d03ad4019852b08a92e64ea187b933135687bfe2747307")
with gzip.open(base,"rb") as f: old=f.read(32*1024*1024+1)
assert len(old)<=32*1024*1024 and sha(old)=="b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1"
pins={
    "_linprog.py":"66633d0193e4482a54f38f4890f15d0437aea9eacc6c2ac3b41746b81c72513d",
    "_linprog_doc.py":"b913df6556cecd88590be392875e7c016bde2875ce2f28481eef006baa338ac3",
    "_linprog_highs.py":"32999bba42521a001d08bd9a1a02ca663b8b7eb93b6f799f37438e062484c89a",
    "_linprog_ip.py":"4019548f0ea3977984667a2e131b6e69cd9d9489fd1ad922e72255ce449f7d25",
    "_linprog_rs.py":"c11546671092a68e2db70e023e9997a334af33d5915c3d7bf5f1a21a1f20390e",
    "_linprog_simplex.py":"f7f9f171597ea1f1cdf69fdd0f20b50ba8c794fb6d49f3bd929f16175493e093",
    "_linprog_util.py":"b50fa88b9865cd0fac0be6cf6f345000c09b9f91835632537df62c2d00cbc585",
    "_remove_redundancy.py":"d34fd973cff9b98eaada906bf20bb6fc0624ee45fd6018c5f0ba9ac60a932946",
    "_highspy/__init__.py":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "_highspy/_highs_wrapper.py":"c15a943a0985bf716d84b93719d0b2f572e698373655ab0258614b4b2ab67303",
}
notices={
    "LICENSE.txt":"LICENSE.txt",
    "extern/LICENCE_1_0.txt":"NOTICE-boost.txt",
    "extern/filereaderlp/LICENSE":"NOTICE-filereaderlp.txt",
    "extern/pdqsort/license.txt":"NOTICE-pdqsort.txt",
}
def member(t,name):
    item=t.getmember("scipy-1.18.1/"+name)
    assert item.isfile() and 0<=item.size<=128*1024,item
    r=t.extractfile(item).read()
    assert len(r)==item.size
    return r
with tarfile.open(src,"r:gz") as t:
    additions = {}
    for name,dig in pins.items():
        full="scipy/optimize/"+name
        data=member(t,full)
        assert sha(data)==dig,(name,sha(data),dig)
        compile(data,full,"exec")
        additions[full]=data
    for srcname,dst in notices.items():
        additions["scipy/optimize/_highspy/"+dst]=member(t,"subprojects/highs/"+srcname)

opt_init="scipy/optimize/__init__.py"
# Append only; no change to old exports or eager import of the LP dependency tree.
append=b'''
from ._optimize import OptimizeWarning

__all__ += ("OptimizeWarning", "linprog")

def __getattr__(name):
    if name == "linprog":
        from ._linprog import linprog
        globals()[name] = linprog
        return linprog
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
'''
target=O/"python-lib-candidate.zip"
assert not target.exists()
with zipfile.ZipFile(io.BytesIO(old)) as baseline, zipfile.ZipFile(target,"x") as out:
    entries=baseline.infolist()
    assert len(entries)==len({i.filename for i in entries})==2656
    names=set(baseline.namelist())
    assert not names & additions.keys()
    assert names >= {opt_init,"scipy/linalg/interpolative.py","scipy/sparse/__init__.py","scipy/optimize/_optimize.py"}
    original=baseline.read(opt_init)
    assert b"__getattr__" not in original and b"linprog" not in original
    compile(original+append,opt_init,"exec")
    expected={}
    for i in entries:
        raw=baseline.read(i)
        if i.filename==opt_init:
            raw+=append
        expected[i.filename]=sha(raw)
        out.writestr(copy(i),raw,compress_type=i.compress_type,compresslevel=6)
    for name, data in sorted(additions.items()):
        info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
        info.create_system=3; info.external_attr=(stat.S_IFREG|0o644)<<16
        out.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
        expected[name]=sha(data)
new=target.read_bytes()
assert len(new)<=32*1024*1024
with zipfile.ZipFile(target) as newzip:
    assert len(newzip.infolist())==len(expected) and set(newzip.namelist())==set(expected)
    assert all(sha(newzip.read(n))==d for n,d in expected.items())
    assert sha(newzip.read(opt_init))==sha(original+append)
zipped=gzip.compress(new,compresslevel=6,mtime=0)
assert len(zipped)<=32*1024*1024
(O/"python-lib-candidate.zip.gz").write_bytes(zipped)
manifest={
    "base_zip_sha256":sha(old),"base_zip_bytes":len(old),
    "new_zip_sha256":sha(new),"new_zip_bytes":len(new),
    "new_gz_sha256":sha(zipped),"new_gz_bytes":len(zipped),
    "old_entries":2656,"unchanged_existing_entries":2655,"new_entries":len(expected),
    "changed":[opt_init],"changed_source_sha256":sha(original+append),
    "additions_sha256":{k:sha(v) for k,v in sorted(additions.items())},
    "pack_tool":{"python":sys.version.split()[0],"zlib":zlib.ZLIB_RUNTIME_VERSION},
}
(O/"zip-evidence.json").write_text(json.dumps(manifest,sort_keys=True,indent=2)+"\n")
print(json.dumps(manifest,sort_keys=True))
