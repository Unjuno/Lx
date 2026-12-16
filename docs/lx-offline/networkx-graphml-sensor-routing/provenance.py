"""Compare archived NetworkX source with the existing pinned official wheel RECORD."""
import base64,csv,hashlib,io,json,sys,zipfile
from pathlib import Path
wheel,archive=(Path(n) for n in sys.argv[1:])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(wheel)=="e3fd2c13a7814cee3746340d8d7f8598a67f16a58bf47fb7f8793fab6efca1b0"
with zipfile.ZipFile(wheel) as w,zipfile.ZipFile(archive) as z:
    rec=dict((n,h) for n,h,_ in csv.reader(io.StringIO(w.read("networkx-3.7.dist-info/RECORD").decode())))
    a={n:z.read(n) for n in z.namelist() if n.startswith("networkx/") and n.endswith(".py")}
    assert a and "networkx/readwrite/graphml.py" in a and "networkx/algorithms/shortest_paths/weighted.py" in a
    changed={}
    for n,b in a.items():
        upstream=w.read(n)
        uh=hashlib.sha256(upstream)
        assert rec[n]=="sha256="+base64.urlsafe_b64encode(uh.digest()).decode().rstrip("=")
        if upstream!=b:
            assert n=="networkx/utils/decorators.py"
            assert upstream.replace(b"import bz2\n", b"def _open_bz2(*args, **kwargs):\n    import bz2\n    return bz2.BZ2File(*args, **kwargs)\n\n",1).replace(b'".bz2": bz2.BZ2File,',b'".bz2": _open_bz2,',1)==b
            changed[n]=dict(original=uh.hexdigest(),archive=hashlib.sha256(b).hexdigest(),
                            existing_difference="lazy bz2 import; GraphML BytesIO path does not use bz2")
    assert len(a)==289 and len(changed)==1
    print(json.dumps(dict(verbatim_archived_modules=len(a)-len(changed),existing_adaptations=changed,
                          official_wheel_sha256=sha(wheel),runtime_sha256=sha(archive),
                          graphml_sha256=hashlib.sha256(a["networkx/readwrite/graphml.py"]).hexdigest(),
                          dijkstra_sha256=hashlib.sha256(a["networkx/algorithms/shortest_paths/weighted.py"]).hexdigest()),sort_keys=True))
