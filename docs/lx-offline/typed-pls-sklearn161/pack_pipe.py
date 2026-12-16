"""Pack genuine median imputation and PLSRegression in the known offline LX closure."""
from io import BytesIO
import sys
from pathlib import Path
from zipfile import ZipFile
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"sklearn-161")]
import pack_lx_project as lx
from pack_job import BUNDLE,DEPS
from pipe_extract import closure
base,deps,source=map(Path,sys.argv[1:])
lx.load(deps,DEPS)
with ZipFile(BytesIO(lx.load(base,BUNDLE))) as z:
    data={n:z.read(n) for n in z.namelist() if not n.startswith("sklearn/cluster/")
          and n!="sklearn/naive_bayes.py" and not n.endswith("_fixture.py")}
data.update(closure(source))
data["lx_model.py"]=(HERE/"pipe_job.py").read_bytes()
data["pipe_eval.py"]=(HERE/"pipe_eval.py").read_bytes()
data["typed_job.py"]=(HERE/"typed_job.py").read_bytes()
data["job.json"]=(HERE/"fixture.json").read_bytes()
a=lx.encode(data)
if len(a)>256*1024 or a!=lx.encode(data):
    raise ValueError("archive too large or unstable")
sys.stdout.buffer.write(a)
