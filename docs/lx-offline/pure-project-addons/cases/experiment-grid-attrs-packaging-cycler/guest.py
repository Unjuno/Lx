import hashlib
import importlib.metadata as md
import json
import sys
import zipfile
import attrs
import cycler
import packaging
from lx_experiment_grid import solve

modules = (attrs, cycler, packaging)
assert all(m.__file__ == "/work/project.zip/"+m.__name__+"/__init__.py" for m in modules)
versions = {m.__name__: md.version(m.__name__) for m in modules}
assert versions == {"attrs":"26.1.0","cycler":"0.12.1","packaging":"26.4"}
with zipfile.ZipFile("/work/project.zip") as archive:
    original = archive.read("experiment-default.json")
    changed = archive.read("experiment-changed.json")
cases = [solve(s) for s in (original, changed)]
try:
    solve(b'{"schema":"lx.experiment-grid/v1","requirement":"numpy>=2","candidates":["2.2.6"],"alpha":[true],"beta":[2]}')
except ValueError:
    rejects_bool = True
else:
    raise AssertionError("bool is not an experiment axis integer")
print(json.dumps({"schema":"lx.experiment-grid-proof/v1","python":sys.version.split()[0],
                  "versions":versions,"inputs_sha256":[hashlib.sha256(s).hexdigest() for s in (original,changed)],
                  "cases":cases,"noninteger_input_rejected":rejects_bool},sort_keys=True,separators=(",",":")))
