"""Build either distinct offline project with an exact numeric model handoff."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile
HERE=Path(__file__).resolve().parent
base,deps,job_path,model_path,helper=map(Path,sys.argv[1:])
sys.path[:0]=[str(HERE),str(helper)]
import pack_lx_project as lx
from pack_job import BUNDLE,DEPS
from nb_numeric import dump,read
lx.load(deps,DEPS)
raw=job_path.read_bytes()
job=read(raw)
with ZipFile(BytesIO(lx.load(base,BUNDLE))) as z:
    data={n:z.read(n) for n in z.namelist()
          if not n.startswith("sklearn/cluster/") and not n.endswith("_fixture.py")}
data["lx_model.py"]=(HERE/"nb_job.py").read_bytes()
data["nb_numeric.py"]=(HERE/"nb_numeric.py").read_bytes()
data["job.json"]=raw
if job["kind"]=="predict":
    model=model_path.read_bytes()
    if model!=dump(read(model)) or sha256(model).hexdigest()!=job["model_sha256"]:
        raise ValueError("invalid transferred model")
    data["model.json"]=model
archive=lx.encode(data)
if len(archive)>256*1024 or archive!=lx.encode(data):
    raise ValueError("archive too large or unstable")
sys.stdout.buffer.write(archive)
