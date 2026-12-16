"""Recover original LSMR, with a scoped matrix-free protocol adapter."""
import ast
from hashlib import sha256
from pathlib import Path
import sys
from io import BytesIO
from zipfile import ZipFile, ZipInfo, ZIP_STORED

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

REPLACED={
 "sparse/__init__.py":"b74dd4da3bcbfcd955f62ada2de00a75da90aac35397f915361c1a60ca71e674",
 "sparse/linalg/__init__.py":"12e50e081e98d4f170d7fbd37dcec5e5e31d08e31070bc0eee2825d3f4329a29",
 "sparse/linalg/_interface.py":"cd41ae65f6f4c5281e81c5daa5b4002aba21f2a80045cc02ea894862b654c0ec",
 "sparse/linalg/_isolve/__init__.py":"67f7905186dee9158c48d8b4f53f537cf1169bc46c5717082980258a133e53e7",
 "sparse/linalg/_isolve/lsqr.py":"dfe3d43c1ed6c63bbc6d00a6c9ca1c5bd318a657c31e556c75a1cf3ab0ba5c69",
}
BASE="1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362"

def overlay(base,src):
    if sha256(base).hexdigest()!=BASE:
        raise ValueError("incorrect public compact base")
    files=generate(src)
    output=BytesIO(base)
    with ZipFile(output,"a") as z:
        prior=set(z.namelist())
        if len(prior)!=len(z.infolist()):
            raise ValueError("duplicate donor paths")
        for path,b in sorted(files.items()):
            name="scipy/"+path
            if path not in REPLACED:
                if z.read(name)!=b:raise ValueError("original LSMR kernel differs")
                continue
            if sha256(z.read(name)).hexdigest()!=REPLACED[path]:
                raise ValueError("unexpected scoped donor member: "+path)
            # Drop only the pinned obsolete central-directory record. Old
            # local data remains unreachable, untouched members are unchanged.
            z.filelist.remove(z.NameToInfo.pop(name))
            i=ZipInfo(name,(1980,1,1,0,0,0));i.create_system=3;i.external_attr=0o100644<<16
            compile(b,name,"exec");z.writestr(i,b,compress_type=ZIP_STORED)
    with ZipFile(output) as z:
        if set(z.namelist())!=prior or len(z.infolist())!=len(prior) or z.testzip() is not None:
            raise ValueError("bad scoped overlay directory")
        if any(z.read("scipy/"+path)!=b for path,b in files.items()):
            raise ValueError("overlay readback mismatch")
    return output.getvalue()

if __name__=="__main__":
    if len(sys.argv)==4:
        src,base,out=map(Path,sys.argv[1:])
        b=overlay(base.read_bytes(),src)
        with out.open("xb") as f:f.write(b)
        print(sha256(b).hexdigest(),len(b),out.name)
    else:
        src,out=map(Path,sys.argv[1:])
        for name,b in generate(src).items():
            dest=out/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            compile(b,name,"exec")
            with dest.open("xb") as f:f.write(b)
            print(sha256(b).hexdigest(),name)
