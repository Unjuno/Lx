"""Pack the pinned upstream QDA implementation and deterministic fixture."""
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
from qda_extract import select

PINS={
    "qda_extract.py": "2f0c229d9f8183e6907815a87255ed34491abb1464d01c0442d1797917fe3e60",
    "qda_eval.py": "fbdbd36196e4669235eff83ac2105bfcfca97b035a70a6ca47de0143ae6e956e",
    "qda_job.py": "4fdf5acb06040abbe9f0402c74ee528f380080d530cc17aa17d86a0f81c717a9",
    "qda-job.json": "f2cb91c997eb157a2eca2523f831104025a01e19febedadb8abcb2aa8aaf63e4"
}
for n,want in PINS.items():
    if sha256((HERE/n).read_bytes()).hexdigest()!=want:
        raise ValueError("wrong QDA input: "+n)


def pack(base,deps,source):
    lx.load(deps,DEPS)
    with ZipFile(BytesIO(lx.load(base,BUNDLE))) as z:
        data={n:z.read(n) for n in z.namelist() if not n.startswith("sklearn/cluster/")
              and n!="sklearn/naive_bayes.py" and not n.endswith("_fixture.py")}
    data["sklearn/discriminant_analysis.py"]=select(source)
    data["qda_eval.py"]=(HERE/"qda_eval.py").read_bytes()
    data["lx_model.py"]=(HERE/"qda_job.py").read_bytes()
    data["job.json"]=(HERE/"qda-job.json").read_bytes()
    return lx.encode(data)


if __name__=="__main__":
    args=[Path(x) for x in sys.argv[1:]]
    a=pack(*args)
    if len(a)>256*1024 or a!=pack(*args):
        raise ValueError("archive too large or unstable")
    sys.stdout.buffer.write(a)
