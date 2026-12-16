"""Recover unchanged SciPy Krogh/Hermite interpolation source spans."""
import ast
from hashlib import sha256
from pathlib import Path
import sys
from io import BytesIO
from zipfile import ZipFile, ZipInfo, ZIP_STORED

PIN="5219d30d9bac0c9bfd99d23b878fcf4859105ef7ebb893458564c2d517995cbe"

def generate(src):
    b=(src/"_polyint.py").read_bytes()
    if sha256(b).hexdigest()!=PIN:raise ValueError("incorrect upstream polyint source")
    s=b.decode(); lines=s.splitlines(keepends=True)
    nodes={n.name:n for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
    def span(k):
        n=nodes[k]
        return "".join(lines[min([n.lineno]+[d.lineno for d in n.decorator_list])-1:n.end_lineno])
    poly="""import warnings
from types import GenericAlias
import numpy as np
from scipy._lib._util import _asarray_validated, float_factorial

"""
    poly+="\n\n".join(span(k) for k in ("_isscalar","_Interpolator1D","_Interpolator1DWithDerivatives","KroghInterpolator","krogh_interpolate"))
    entry="""import itertools
import numpy as np
from ._polyint import KroghInterpolator

def calibrate(xi, yi, query):
    xi,yi,q=(np.asarray(v,dtype=float) for v in (xi,yi,query))
    if xi.ndim!=1 or not 2<=len(xi)<=8 or yi.shape!=xi.shape or q.ndim!=1 or not 1<=len(q)<=16:
        raise ValueError("bounded scalar Hermite input required")
    if not all(np.isfinite(v).all() for v in (xi,yi,q)):
        raise ValueError("nonfinite interpolation inputs")
    if np.max(np.abs(xi))>1 or np.max(np.abs(yi))>1e6:
        raise ValueError("normalize node coordinates to [-1,1]")
    if np.any(np.diff(xi)<0) or any(len(list(g))>3 for _,g in itertools.groupby(xi)):
        raise ValueError("sorted nodes with at most three contiguous constraints per site required")
    uq=np.unique(xi)
    if len(uq)<2 or np.min(np.diff(uq))<1/128:
        raise ValueError("distinct sites need separation at least 1/128")
    if np.any(q<xi[0]) or np.any(q>xi[-1]):
        raise ValueError("extrapolation is not supported")
    model=KroghInterpolator(xi,yi)
    result=model.derivatives(q,der=3)
    if not np.isfinite(result).all():
        raise ValueError("nonfinite result")
    return result

__all__=["KroghInterpolator","calibrate"]
"""
    return {"_polyint.py":poly.encode(),"__init__.py":entry.encode()}

def overlay(base,src):
    if sha256(base).hexdigest()!="1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362":
        raise ValueError("incorrect compact public base")
    output=BytesIO(base)
    with ZipFile(output,"a") as z:
        old=set(z.namelist())
        for name,b in sorted(generate(src).items()):
            name="scipy/interpolate/"+name
            if name in old:raise ValueError("cannot replace "+name)
            compile(b,name,"exec")
            i=ZipInfo(name,(1980,1,1,0,0,0));i.create_system=3;i.external_attr=0o100644<<16
            z.writestr(i,b,compress_type=ZIP_STORED)
    return output.getvalue()

if __name__=="__main__":
    if len(sys.argv)==4:
        src,base,out=map(Path,sys.argv[1:])
        b=overlay(base.read_bytes(),src)
        with out.open("xb") as f:f.write(b)
        print(sha256(b).hexdigest(),len(b),out.name)
    else:
        src,out=map(Path,sys.argv[1:])
        out.mkdir(parents=True)
        for n,b in generate(src).items():
            compile(b,n,"exec");(out/n).write_bytes(b)
            print(sha256(b).hexdigest(),n)
