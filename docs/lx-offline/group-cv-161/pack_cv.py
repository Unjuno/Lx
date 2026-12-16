"""Prepare only the bounded pinned group-leakage workload."""
from hashlib import sha256
from io import BytesIO
import sys
from pathlib import Path
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"sklearn-161"))
sys.path.insert(0,str(HERE))
import pack_lx_project as lx
from pack_job import BUNDLE, DEPS
from cv_extract import select

PINS={
    "cv_extract.py": "f9684de648de2c47fe525066439d4e6a6a64c54c6cbf03bdba09030aaad9d902",
    "cv_eval.py": "fe90b6772cdf889adfe37f40cbefd19c2fc6f50b81d6577bddf8e41ebbd04bf9",
    "cv_job.py": "003a8bd657838460099bcc08ea900688e04699301f1ecb5b5df3523c47ba6101",
    "cv-job.json": "b727f91a04dfbc33bbac5dafbad4275a54fb1ff50680bed06534d06ed026b342"
}
for n,want in PINS.items():
    if sha256((HERE/n).read_bytes()).hexdigest()!=want:
        raise ValueError("wrong CV input: "+n)


def pack(base,deps,source):
    lx.load(deps,DEPS)
    with ZipFile(BytesIO(lx.load(base,BUNDLE))) as z:
        data={n:z.read(n) for n in z.namelist() if not n.startswith("sklearn/cluster/")
              and not n.endswith("_fixture.py")}
    data["sklearn/model_selection/__init__.py"]=b"from ._split import KFold, GroupKFold\n"
    data["sklearn/model_selection/_split.py"]=select(source)
    data["cv_eval.py"]=(HERE/"cv_eval.py").read_bytes()
    data["lx_model.py"]=(HERE/"cv_job.py").read_bytes()
    data["job.json"]=(HERE/"cv-job.json").read_bytes()
    return lx.encode(data)


if __name__=="__main__":
    args=[Path(x) for x in sys.argv[1:]]
    a=pack(*args)
    if len(a)>256*1024 or a!=pack(*args):
        raise ValueError("archive too large or unstable")
    sys.stdout.buffer.write(a)
