"""Pack existing genuine GaussianNB with a bounded JSON-lines fixture."""
from io import BytesIO
import json
import sys
from pathlib import Path
from zipfile import ZipFile
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"sklearn-161")]
import pack_lx_project as lx
from pack_job import BUNDLE,DEPS
from attest import audit_bytes
base,deps,source=map(Path,sys.argv[1:])
lx.load(deps,DEPS)
with ZipFile(BytesIO(lx.load(base,BUNDLE))) as z:
    data={n:z.read(n) for n in z.namelist() if not n.startswith("sklearn/cluster/") and not n.endswith("_fixture.py")}
audit_bytes(source,data["sklearn/naive_bayes.py"])
fixture=json.loads((HERE/"fixture.json").read_bytes())
rows=fixture.pop("rows")
data["stream.json"]=b"".join((json.dumps(r,separators=(",",":"))+"\n").encode() for r in rows)
data["job.json"]=json.dumps(fixture,separators=(",",":")).encode()
data["lx_model.py"]=(HERE/"stream_job.py").read_bytes()
data["stream_eval.py"]=(HERE/"stream_eval.py").read_bytes()
a=lx.encode(data)
if len(a)>256*1024 or a!=lx.encode(data):
    raise ValueError("archive too large or unstable")
sys.stdout.buffer.write(a)
