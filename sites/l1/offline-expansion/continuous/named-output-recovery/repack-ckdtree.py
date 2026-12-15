#!/usr/bin/env python3
"""Restore only the original LX v51 public cKDTree package export."""
import ast
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

root, olddir, out=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(b,h):
    assert sha(b)==h,(sha(b),h)
    return b
base=pin((root/"lx-highs-fft-0de7855f.zip.gz").read_bytes(),
         "b4ae65c80a80c7bf134a2a473f6c93770dfb749b4f7e0c4fd23369e313191471")
with gzip.GzipFile(fileobj=io.BytesIO(base)) as f: raw=f.read(32*1024*1024+1)
pin(raw,"0de7855f5eee7fd9ea4c7bdefccd970d0a3b60b53079126ffdcfaf61b81a752d")
p=pin((olddir/"pack.py").read_bytes(),
      "90e2c5ac6c085dcca80dd4c828404aa4348cd38c0f6cbed6f605dd1a1703b41c")
pin((olddir/"canary.py").read_bytes(),
    "3c2fdaea6441be74814b7eb37923e1776239094f6d35426279ef6bc1ff30c7eb")
oldlog=pin((olddir/"check.log").read_bytes(),
           "c7436ff28ba32ede3ccc087e27ca4791f937ae3344a777056fc1dd95026ff623")
reg=pin((root/"registration.json").read_bytes(),
        "b92615e247f97b111d5ec3ba847c9be006b86f67f7a8e4437dbcfb808e2373fb")
assert json.loads(reg)["after"]["scipy.spatial._ckdtree"]=="_ckdtree"
assignment,=[n for n in ast.walk(ast.parse(p)) if isinstance(n,ast.Assign)
             and any(getattr(t,"id",None)=="body" for t in n.targets)]
init=ast.literal_eval(assignment.value).encode()
pin(init,"a815c83209b066419dfacef05af505c33d4abf1c58bb6d0a4af67206d21dc89a")
assert (out/"ckdtree-candidate.zip.gz").exists() is False
arch=io.BytesIO(raw)
names={}
with zipfile.ZipFile(arch,"a") as z:
    oldnames=z.namelist()
    assert len(oldnames)==len(set(oldnames))==2686
    assert not any(n.startswith("scipy/spatial/") for n in oldnames)
    for n in oldnames: names[n]=sha(z.read(n))
    z.writestr(zipfile.ZipInfo("scipy/spatial/__init__.py"),init,
               compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
with zipfile.ZipFile(arch) as z:
    assert len(z.namelist())==2687
    assert set(z.namelist())-names.keys()=={"scipy/spatial/__init__.py"}
    assert all(sha(z.read(name))==h for name,h in names.items())
    assert z.read("scipy/spatial/__init__.py")==init
updated=arch.getvalue()
assert len(updated)<=32*1024*1024
gz=gzip.compress(updated,compresslevel=6,mtime=0)
assert len(gz)<=32*1024*1024
(out/"ckdtree-candidate.zip.gz").write_bytes(gz)
o={"prior_zip_sha256":sha(raw),"prior_entries_preserved":len(names),
   "new_entries":len(names)+1,"new_archive_sha256":sha(updated),"new_archive_bytes":len(updated),
   "new_gz_sha256":sha(gz),"new_gz_bytes":len(gz),
   "added_member":"scipy/spatial/__init__.py","added_payload_sha256":sha(init),
   "historical_fixture_sha256":sha((olddir/"canary.py").read_bytes()),
   "v51_legacy_stdout":json.loads(oldlog.splitlines()[0])["result"],
   "v51_fuel_logged":json.loads(oldlog.splitlines()[0])["fuel"],
   "wasm_preserved":True}
(out/"package-evidence.json").write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
print(json.dumps(o,sort_keys=True))
