"""Extract only pinned upstream SciPy Python import-frontier members in memory."""
import hashlib,io,json,sys,tarfile,zipfile
from pathlib import Path

sdist,out = map(Path,sys.argv[1:])
raw = sdist.read_bytes()
sha = lambda data: hashlib.sha256(data).hexdigest()
assert len(raw)==30781235 and sha(raw)=="52c4b7422442aba924d03ad4019852b08a92e64ea187b933135687bfe2747307"
wanted = {
 "scipy/optimize/_milp.py", "scipy/optimize/_constraints.py",
 "scipy/optimize/_linprog_highs.py","scipy/optimize/_highspy/__init__.py",
 "scipy/optimize/_highspy/_highs_wrapper.py",
 "scipy/optimize/elementwise.py","scipy/optimize/_elementwise.py",
 "scipy/optimize/_bracket.py","scipy/optimize/_chandrupatla.py","LICENSE.txt",
}
data = {}
prefix = "scipy-1.18.1/"
with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as t:
    for i in t:
        if not i.name.startswith(prefix):continue
        name=i.name.removeprefix(prefix)
        if name not in wanted:continue
        assert name not in data and i.isfile() and 0<=i.size<=512*1024
        handle=t.extractfile(i)
        assert handle is not None
        with handle as f: data[name]=f.read(i.size+1)
        assert len(data[name])==i.size
assert set(data)==wanted
data["licenses/scipy-1.18.1.txt"]=data.pop("LICENSE.txt")
buf=io.BytesIO()
with zipfile.ZipFile(buf,"w",allowZip64=False) as z:
    for name,payload in sorted(data.items()):
        z.writestr(zipfile.ZipInfo(name,(1980,1,1,0,0,0)),payload,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
packed=buf.getvalue()
assert len(packed)<=256*1024
assert len(packed)==43467 and sha(packed)=='7074940c4a9910445aaa10fee1e5b43b4616565b637314f1b14f53b9a5cebe4c'
with zipfile.ZipFile(io.BytesIO(packed)) as z:
    assert z.testzip() is None and all(z.read(n)==v for n,v in data.items())
with out.open("xb") as f:f.write(packed)
print(json.dumps({"bytes":len(packed),"sha256":sha(packed),"members":{n:sha(b) for n,b in data.items()}},sort_keys=True))
