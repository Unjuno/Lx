"""Stage exact SciPy scalar/elementwise optimization namespace in a fresh LX ZIP."""
from copy import copy
import hashlib,json,sys
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from build_bounded_scalar import generate
PIN_BASE="1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362"
LOCK=Path(__file__).with_name("scipy_scalar_sources.json")
INIT=b"""from ._root_scalar import root_scalar
from ._zeros_py import RootResults, bisect, brentq, brenth, ridder, newton, toms748
from ._optimize import OptimizeResult, OptimizeWarning, minimize_scalar
from . import elementwise

# minimize_scalar is the bounded-only profile. Other optimizers are not bundled.
__all__ = ["root_scalar", "RootResults", "bisect", "brentq", "brenth", "ridder",
           "newton", "toms748", "OptimizeResult", "OptimizeWarning", "minimize_scalar", "elementwise"]
"""
def sha(b):return hashlib.sha256(b).hexdigest()
def stage(src,native,base,dst):
    lock=json.loads(LOCK.read_bytes())
    files={}
    for n,h in lock["source"].items():
        raw=(src/n).read_bytes()
        if sha(raw)!=h:raise ValueError("wrong source: "+n)
        files[n]=raw
    for n,h in lock["native_objects"].items():
        if sha((native/n).read_bytes())!=h:
            raise ValueError("wrong extension object: "+n)
    if sha(base.read_bytes()) != PIN_BASE:raise ValueError("wrong Sparse base")
    layer={"scipy/optimize/"+n:b for n,b in files.items() if n.endswith(".py")}
    layer["scipy/optimize/_optimize.py"]=generate(src/"_optimize.py").encode()
    layer["scipy/optimize/__init__.py"]=INIT
    for n,b in layer.items():compile(b,n,"exec",dont_inherit=True)
    with ZipFile(base) as original:
        names=original.namelist()
        if len(names)!=len(set(names)) or any(n.startswith("scipy/optimize/") for n in names):
            raise ValueError("unexpected existing optimize namespace")
        assert "scipy/_lib/_elementwise_iterative_method.py" in names
        with ZipFile(dst,"x") as out:
            for old in original.infolist():out.writestr(copy(old),original.read(old))
            for n,b in sorted(layer.items()):
                out.writestr(ZipInfo(n),b,compress_type=ZIP_DEFLATED,compresslevel=9)
        with ZipFile(dst) as out:
            assert out.testzip() is None
            assert all(original.read(n)==out.read(n) for n in names)
    raw=dst.read_bytes()
    assert len(raw)<32<<20
    print(json.dumps(dict(zip_sha256=sha(raw),bytes=len(raw),unchanged=len(names),
              additions=sorted(layer),required_builtins=["scipy.optimize._zeros","scipy.optimize._group_columns"],
              scope="static ZIP only; run requires both listed builtins and a verified metered runtime"),indent=2))
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
