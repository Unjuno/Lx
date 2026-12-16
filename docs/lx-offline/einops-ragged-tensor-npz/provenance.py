"""Compare the pinned runtime Einops modules to the official local wheel RECORD."""
import base64,csv,hashlib,io,json,sys,zipfile
from pathlib import Path
whl,arch=map(Path,sys.argv[1:])
sha=lambda v:hashlib.sha256(v).hexdigest()
assert sha(whl.read_bytes())=="54058201ac7087911181bfec4af6091bb59380360f069276601256a76af08193"
with zipfile.ZipFile(whl) as w,zipfile.ZipFile(arch) as z:
    records={n:h for n,h,k in csv.reader(io.StringIO(w.read("einops-0.8.2.dist-info/RECORD").decode()))}
    names=[n for n in z.namelist() if n.startswith("einops/") and n.endswith(".py")]
    items={}
    for n in names:
        b=z.read(n);h=hashlib.sha256(b)
        assert b==w.read(n) and records[n]=="sha256="+base64.urlsafe_b64encode(h.digest()).decode().rstrip("=")
        items[n]=h.hexdigest()
    assert "einops/packing.py" in items and "einops/einops.py" in items
    print(json.dumps(dict(wheel_sha256=sha(whl.read_bytes()),runtime_archive_sha256=sha(arch.read_bytes()),
                          exact_python_modules=len(items),sources=items),sort_keys=True,indent=2))
