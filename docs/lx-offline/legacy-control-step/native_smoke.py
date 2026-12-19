"""Run the original packaged entry once on native CPython, not WASI."""
from contextlib import redirect_stdout
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
from io import StringIO, BytesIO
import json
import os
from pathlib import Path
import runpy
import sys
from time import perf_counter
from zipfile import ZipFile

wheel=Path(sys.argv[1]).resolve()
cache=Path(sys.argv[2]).resolve()
if not cache.is_dir() or cache==Path.home():
    raise ValueError("provide a precreated isolated Matplotlib cache directory")
os.environ.update(MPLBACKEND="Agg", MPLCONFIGDIR=str(cache), OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
root=Path(__file__).resolve().parent
prepare=runpy.run_path(str(root/"prepare.py"))["prepare"]
project,_,manifest=prepare(wheel)
oracle=runpy.run_path(str(root/"verify_stdout.py"))
sys.path.insert(0,str(wheel))
with ZipFile(BytesIO(project)) as z:
    name=manifest["entry_module"]+".py"
    code=compile(z.read(name),name,"exec")
wire=StringIO()
t=perf_counter()
with redirect_stdout(wire):
    exec(code,{"__name__":"__main__"})
ms=(perf_counter()-t)*1000
raw=wire.getvalue().encode("utf-8")
payload=oracle["strict_stdout"](raw)
certificate=oracle["check_result"](payload)
rejects=0
for key,bad in (("response",payload["response"][:-1]),("response",[0]*101),
                ("times",payload["times"][::-1]),("control","0.15.0"),("kernel","replacement")):
    mutated=deepcopy(payload); mutated[key]=bad
    try: oracle["check_result"](mutated)
    except ValueError: rejects+=1
    else: raise AssertionError(key)
for bad in (raw.replace(b'"times":[0.0',b'"times":[true'), raw.replace(b'"response":[0.0',b'"response":[NaN')):
    if bad==raw: raise AssertionError("untested negative")
    try: oracle["check_result"](oracle["strict_stdout"](bad))
    except ValueError: rejects+=1
    else: raise AssertionError("malformed values accepted")
assert rejects==7
print(json.dumps({
    "scope":"native Python with pinned source wheel; not WASI or hosted",
    "manifest":manifest,"elapsed_ms":round(ms,3),"utc":datetime.now(timezone.utc).isoformat(),
    "stdout":raw.decode(),"stdout_bytes":len(raw),"stdout_sha256":sha256(raw).hexdigest(),
    "certificate":certificate,"negative_rejections":rejects,
},sort_keys=True,indent=2))
