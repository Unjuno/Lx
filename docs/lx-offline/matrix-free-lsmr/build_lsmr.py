"""Recover original LSMR, with a scoped matrix-free protocol adapter."""
import ast
from hashlib import sha256
from pathlib import Path
import sys

PINS={
 "lsmr.py":"70bf4c8ff30e3c796b4eb6f620b157a051d5bbacd2937aefdf947350a0118e7e",
 "lsqr.py":"dfe3d43c1ed6c63bbc6d00a6c9ca1c5bd318a657c31e556c75a1cf3ab0ba5c69",
}

def generate(src):
    original={}
    for path,pin in PINS.items():
        b=(src/path).read_bytes()
        if sha256(b).hexdigest()!=pin:raise ValueError("incorrect upstream file "+path)
        original[path]=b
    source=original["lsqr.py"].decode()
    n=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=="_sym_ortho")
    sym="".join(source.splitlines(keepends=True)[n.lineno-1:n.end_lineno])
    interface="""import numpy as np

class BoundedOperator:
    \"""Narrow internal protocol for this LX profile, not scipy.LinearOperator.\"""
    ndim=2
    dtype=np.dtype(float)

    def __init__(self,shape,matvec,rmatvec):
        if len(shape)!=2 or not all(type(n) is int and 1<=n<=63 for n in shape):
            raise ValueError("invalid operator shape")
        if not callable(matvec) or not callable(rmatvec):raise ValueError("operator requires adjoint")
        self.shape=shape;self.matvec=matvec;self.rmatvec=rmatvec

def aslinearoperator(a):
    if type(a) is not BoundedOperator:raise TypeError("only a validated LX operator is supported")
    return a
"""
    return {"sparse/__init__.py":b'"""Scoped matrix-free LX package, not SciPy sparse matrices."""\n',
            "sparse/linalg/__init__.py":b"from ._isolve.lsmr import lsmr\n__all__=['lsmr']\n",
            "sparse/linalg/_interface.py":interface.encode(),
            "sparse/linalg/_isolve/__init__.py":b"",
            "sparse/linalg/_isolve/lsmr.py":original["lsmr.py"],
            "sparse/linalg/_isolve/lsqr.py":("import numpy as np\nfrom math import sqrt\n\n"+sym).encode()}

if __name__=="__main__":
    src,out=map(Path,sys.argv[1:])
    for name,b in generate(src).items():
        dest=out/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        compile(b,name,"exec")
        with dest.open("xb") as f:f.write(b)
        print(sha256(b).hexdigest(),name)
