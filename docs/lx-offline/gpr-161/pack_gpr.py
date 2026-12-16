"""Create deterministic strict LX input for the exact-GP reference case."""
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
from gpr_extract import patch

PINS={
    "gpr-pins.json":"c0145d59592d804470fcadf03815d1f0a31918d1d5b2e932d393ae6235bec07d",
    "gpr_extract.py":"5825fb85a557a3fd4c1ca344af5e8d82ce28c24a3233017e37ce4cb15a27cfaa",
    "gpr_distance.py":"cd4dc6a45e8c202325fe226658bc670cf60f206f2e9464f917529f51d58d3110",
    "gpr_job.py":"f194b57d6e5d5b5f667aefb02d8a0f6270a4bdb52206686e3cfea50b4a3dbb01",
    "gpr-job.json":"f9228a105d5dc4cdf3b07c976fb0009a7181edf2ed163414476196e70e950f83",
}
for n,want in PINS.items():
    if sha256((HERE/n).read_bytes()).hexdigest()!=want:
        raise ValueError("wrong GP input: "+n)


def pack(base,deps,source):
    lx.load(deps,DEPS)
    with ZipFile(BytesIO(lx.load(base,BUNDLE))) as z:
        data={n:z.read(n) for n in z.namelist() if not n.startswith("sklearn/cluster/")
              and n!="sklearn/naive_bayes.py" and not n.endswith("_fixture.py")}
    data.update(patch(source))
    data["lx_model.py"]=(HERE/"gpr_job.py").read_bytes()
    data["job.json"]=(HERE/"gpr-job.json").read_bytes()
    return lx.encode(data)


if __name__=="__main__":
    args=[Path(x) for x in sys.argv[1:]]
    a=pack(*args)
    if len(a)>256*1024 or a!=pack(*args):
        raise ValueError("archive too large or unstable")
    sys.stdout.buffer.write(a)
