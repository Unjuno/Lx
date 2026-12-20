import hashlib
import importlib.metadata
import json
import sys
from zipfile import ZipFile
import trianglesolver
from lx_triangle import solve_input

assert sys.platform=="wasi"
assert trianglesolver.__file__=="/work/project.zip/trianglesolver.py"
assert importlib.metadata.version("trianglesolver")=="1.2"
with ZipFile("/work/project.zip") as archive, archive.open("examples.json") as stream:
    raw=stream.read(4097)
try:
    solve_input(b'{"triangles":[{"mode":"sss","sides":[1,2,3]}]}')
except ValueError:
    refused=True
else:
    raise RuntimeError("expected a degenerate triangle to fail")
print(json.dumps({"schema":"lx.triangle-geometry/v1","python_platform":sys.platform,"version":"1.2",
    "input_sha256":hashlib.sha256(raw).hexdigest(),"triangles":solve_input(raw),"degenerate_rejected":refused},
    sort_keys=True,separators=(",",":"),allow_nan=False))
