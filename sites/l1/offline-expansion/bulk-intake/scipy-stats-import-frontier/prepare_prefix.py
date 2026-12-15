"""Read exact official sdist without extracting; build small import-frontier ZIPs."""
import argparse,hashlib,io,json,tarfile,zipfile
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("sdist",type=Path)
p.add_argument("directory",type=Path)
a=p.parse_args()
src=a.sdist.read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert len(src)==30_781_235 and sha(src)=="52c4b7422442aba924d03ad4019852b08a92e64ea187b933135687bfe2747307"
prefix="scipy-1.18.1/"
members=("scipy/stats/__init__.py","scipy/stats/_stats_py.py","scipy/stats/_warnings_errors.py","scipy/spatial/distance.py","LICENSE.txt")
orig={}
with tarfile.open(fileobj=io.BytesIO(src),mode="r:gz") as archive:
    for member in archive:
        if not member.name.startswith(prefix):continue
        name=member.name.removeprefix(prefix)
        if name not in members:continue
        assert name not in orig and member.isfile() and 1<=member.size<=512*1024
        io_file=archive.extractfile(member)
        assert io_file is not None
        with io_file as f:orig[name]=f.read(member.size+1)
        assert len(orig[name])==member.size
assert set(orig)==set(members)
assert sha(orig["scipy/spatial/distance.py"])=="e0cd0871d483a355eaf656ee0849e6579af45f579f33ec4ca326df2626b3f196"
base={n:orig[n] for n in members if n.startswith("scipy/stats/")}
base["licenses/scipy-1.18.1.txt"]=orig["LICENSE.txt"]
spatial={"scipy/spatial/distance.py":orig["scipy/spatial/distance.py"],
 "scipy/spatial/__init__.py":b'\"\"\"L1 SciPy spatial subset: the upstream cKDTree only.\"\"\"\nfrom ._ckdtree import cKDTree\n__all__ = ["cKDTree"]\n'}
pins={"stats-prefix":(119208,"edc32f2826f251d1551b1cf0858f11a695b4049d6ab5bbc0f800c20686159b4d"),
      "stats-plus-spatial":(139229,"c9f84cb46cbadbc79c3791b6fdbb1e0f12adb66fd922660195223b34134b8f4e")}
for stem,files in (("stats-prefix",base),("stats-plus-spatial",base|spatial)):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",allowZip64=False) as z:
        for name,content in sorted(files.items()):
            entry=zipfile.ZipInfo(name,(1980,1,1,0,0,0))
            z.writestr(entry,content,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    raw=buf.getvalue()
    assert (len(raw),sha(raw))==pins[stem] and len(raw)<256*1024
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None and all(z.read(n)==data for n,data in files.items())
    with (a.directory/(stem+".zip")).open("xb") as f:f.write(raw)
    print(json.dumps({"mode":stem,"bytes":len(raw),"sha256":sha(raw),"members":{n:sha(v) for n,v in files.items()}},sort_keys=True))
