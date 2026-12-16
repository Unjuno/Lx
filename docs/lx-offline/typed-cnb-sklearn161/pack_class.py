"""Pack genuine ComplementNB in the known offline LX closure."""
from io import BytesIO
import sys
from pathlib import Path
from zipfile import ZipFile
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"sklearn-161")]
import pack_lx_project as lx
from pack_job import BUNDLE,DEPS
from cnb_extract import closure
from rank_extract import pack_sources
base,deps,source=map(Path,sys.argv[1:])
lx.load(deps,DEPS)
with ZipFile(BytesIO(lx.load(base,BUNDLE))) as z:
    data={n:z.read(n) for n in z.namelist() if not n.startswith("sklearn/cluster/")
          and n!="sklearn/naive_bayes.py" and not n.endswith("_fixture.py")}
data.update(pack_sources(source))
data.update(closure(source))
data['typed_classifier.py']=(HERE/'typed_classifier.py').read_bytes()
data["lx_model.py"]=(HERE/"class_job.py").read_bytes()
data["class_eval.py"]=(HERE/"class_eval.py").read_bytes()
data["job.json"]=(HERE/"fixture.json").read_bytes()
a=lx.encode(data)
if len(a)>256*1024 or a!=lx.encode(data):
    raise ValueError("archive too large or unstable")
sys.stdout.buffer.write(a)
