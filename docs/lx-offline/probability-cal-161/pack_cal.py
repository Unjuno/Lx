"""Prepare the bounded probability calibration control, without a guest."""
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
from cal_extract import select

PINS={
    "cal_extract.py": "8c4e63de7d270832bcdbc4a705c7395246c8dc875a144d90e1d54e49621e236f",
    "cal_eval.py": "4ea38299d5f98e9ba3ddbe33d306587f17afcfad768fa5e315e670df8a9c28b0",
    "cal_job.py": "070eefcd2f01e65774be9bc1749c461737826a4fc7629260c114700fff0d64a1",
    "cal-job.json": "b4ac0ea20efe528ad638fce29ca1f65cda51b91134b6aabeb1841d3682657712"
}
for n,want in PINS.items():
    if sha256((HERE/n).read_bytes()).hexdigest()!=want:
        raise ValueError("wrong calibration input: "+n)


def pack(base,deps,source):
    lx.load(deps,DEPS)
    with ZipFile(BytesIO(lx.load(base,BUNDLE))) as z:
        data={n:z.read(n) for n in z.namelist() if not n.startswith("sklearn/cluster/")
              and not n.endswith("_fixture.py")}
    data["sklearn/_lx_calibration_scores.py"]=select(source)
    data["cal_eval.py"]=(HERE/"cal_eval.py").read_bytes()
    data["lx_model.py"]=(HERE/"cal_job.py").read_bytes()
    data["job.json"]=(HERE/"cal-job.json").read_bytes()
    return lx.encode(data)


if __name__=="__main__":
    args=[Path(x) for x in sys.argv[1:]]
    a=pack(*args)
    if len(a)>256*1024 or a!=pack(*args):
        raise ValueError("archive too large or unstable")
    sys.stdout.buffer.write(a)
