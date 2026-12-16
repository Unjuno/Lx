"""Build a bounded tree project only; this never instantiates the WASI module."""
from hashlib import sha256,sha1
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"sklearn-161")]
import pack_lx_project as lx
from pack_job import BUNDLE,DEPS
SHA="6c2adae99e8f6c1bd4be58946ee13b302e80ad89292e209d21a10d50a5242fd1"
GIT="646aa7fb034c4dcce9d2330d837d194a3e20f10e"

def source(root):
    raw=(Path(root)/"sklearn/tree/_classes.py").read_bytes()
    if sha256(raw).hexdigest()!=SHA or sha1(b"blob %d\x00"%len(raw)+raw).hexdigest()!=GIT:
        raise ValueError("wrong upstream tree classes")
    return raw

def pack(base,deps,root):
    lx.load(deps,DEPS)
    with ZipFile(BytesIO(lx.load(base,BUNDLE))) as z:
        data={n:z.read(n) for n in z.namelist() if not n.startswith("sklearn/cluster/")
              and n!="sklearn/naive_bayes.py" and not n.endswith("_fixture.py")}
    data["sklearn/tree/_classes.py"]=source(root)
    data["sklearn/tree/__init__.py"]=b"from ._classes import DecisionTreeClassifier\n"
    data["sklearn/neighbors/__init__.py"]=b"# Original quad-tree extension namespace.\n"
    data["tree_eval.py"]=(HERE/"tree_eval.py").read_bytes()
    data["lx_model.py"]=(HERE/"tree_job.py").read_bytes()
    data["job.json"]=(HERE/"fixture.json").read_bytes()
    a=lx.encode(data)
    if len(a)>256*1024 or a!=lx.encode(data):
        raise ValueError("archive too large or unstable")
    return a

if __name__=="__main__":
    sys.stdout.buffer.write(pack(*map(Path,sys.argv[1:])))
