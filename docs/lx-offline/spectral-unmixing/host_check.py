"""Host verification; optional donor mode uses exact Simpson/helpers with native host Voigt/eigh."""
import json,sys
from hashlib import sha256
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from types import ModuleType
from zipfile import ZipFile
import numpy
from scipy.special import voigt_profile as host_voigt

here=Path(__file__).resolve().parent
from workload import read_workload,solve
from verify_workload import check_results

def report(scope):
    cases=read_workload((here/"example.json").read_bytes())
    result=check_results(cases,solve(cases))
    print(json.dumps(dict(scope=scope,certificate=result),sort_keys=True))

if len(sys.argv)!=2:
    report("stock host SciPy and NumPy")
else:
    p=Path(sys.argv[1])
    if sha256(p.read_bytes()).hexdigest()!="4906224b873f202456548265a5f85ee62da67cf45c511c145b2325af86eeaeb6":
        raise ValueError("wrong Simpson overlay")
    with TemporaryDirectory() as tmp, ZipFile(p) as z:
        for n in z.namelist():
            if n.startswith("scipy/") and n.endswith(".py"):
                if ".." in PurePosixPath(n).parts:raise ValueError("unsafe member")
                z.extract(n,tmp)
        for n in list(sys.modules):
            if n=="scipy" or n.startswith("scipy."):del sys.modules[n]
        sp=ModuleType("scipy")
        sp.__path__=[str(Path(tmp)/"scipy")]
        sys.modules["scipy"]=sp
        from scipy.version import version
        sp.__version__=version
        special=ModuleType("scipy.special")
        special.voigt_profile=host_voigt
        sys.modules["scipy.special"]=special
        report("exact donor Simpson and Python closure; host native SciPy Voigt and NumPy eigh")
