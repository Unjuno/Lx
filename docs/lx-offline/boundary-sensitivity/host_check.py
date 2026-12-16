"""Host-only closure check: exact donor SciPy Python, host native NumPy."""
import json, sys, tempfile
from hashlib import sha256
from pathlib import Path, PurePosixPath
from types import ModuleType
from zipfile import ZipFile
import numpy

from workload import read_workload, solve
from verify_workload import check_results

archive=Path(sys.argv[1])
if sha256(archive.read_bytes()).hexdigest()!="cbc4f63fda08320af454cb7de03723a27f9d6212393bb880042b0b0823c8d69f":
    raise ValueError("archive pin mismatch")
with tempfile.TemporaryDirectory() as tmp, ZipFile(archive) as z:
    for n in z.namelist():
        if n.startswith("scipy/") and n.endswith(".py"):
            if ".." in PurePosixPath(n).parts: raise ValueError("unsafe member")
            z.extract(n,tmp)
    # The donor root imports WASI-native _ccallback; it is irrelevant to differentiation.
    scipy=ModuleType("scipy")
    scipy.__path__=[str(Path(tmp)/"scipy")]
    sys.modules["scipy"]=scipy
    from scipy.version import version
    scipy.__version__=version
    raw=Path(__file__).with_name("example.json").read_bytes()
    cases=read_workload(raw)
    got=solve(cases)
    certificate=check_results(cases,got)
    data=json.loads(raw)
    first=data["cases"][0]
    refusals=0
    for k,v in (("time",-0.01),("time",4.01),("rate",0),("rate",float("nan")),("amplitude",True),("model","exec")):
        try:
            read_workload(json.dumps({"schema":1,"cases":[{**first,k:v}]}).encode())
        except ValueError:
            refusals+=1
        else:
            raise AssertionError(f"accepted invalid {k}")
    print(json.dumps(dict(scope="host NumPy, exact donor SciPy Python closure",numpy=numpy.__version__,
                          certificate=certificate,refusals=refusals,raw=got),sort_keys=True))
