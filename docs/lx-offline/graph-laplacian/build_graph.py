"""Recover unchanged SciPy bounded graph Laplacian kernels."""
import ast
from hashlib import sha256
from pathlib import Path
import sys

PIN="d542baff9575532b96c1ea02f3142c15ae56a108ec8aba3faf636e4f4ad3f655"

def generate(src):
    source=(src/"_laplacian.py").read_bytes()
    if sha256(source).hexdigest()!=PIN:raise ValueError("wrong upstream graph source")
    text=source.decode();lines=text.splitlines(keepends=True)
    nodes={n.name:n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}
    header="""import numpy as np

def _dense_only(A):
    if type(A) is not np.ndarray:
        raise TypeError("only the original NumPy graph paths are supplied")
    return False

issparse=_dense_only
is_pydata_spmatrix=_dense_only

"""
    kernel=header+"\n\n".join("".join(lines[nodes[k].lineno-1:nodes[k].end_lineno]) for k in
             ("laplacian","_setdiag_dense","_laplace","_laplace_normed","_laplace_sym","_laplace_normed_sym",
              "_laplacian_dense_flo","_laplacian_dense"))
    ns="""import numpy as np
from ._laplacian import laplacian as _laplacian

def compare_forms(graph, probe, *, normalize, out_degree, symmetrize):
    edge=np.asarray(graph,dtype=float); x=np.asarray(probe,dtype=float)
    if edge.ndim!=2 or edge.shape[0]!=edge.shape[1] or not 1<=len(edge)<=12:
        raise ValueError("small square dense adjacency required")
    if not np.isfinite(edge).all() or np.any(edge<0) or np.any(edge>1e6):
        raise ValueError("finite nonnegative bounded weights required")
    if x.ndim!=2 or x.shape[0]!=len(edge) or not 1<=x.shape[1]<=4 or not np.isfinite(x).all() or np.any(np.abs(x)>1e6):
        raise ValueError("bounded vertex-by-signal probe required")
    if any(type(f) is not bool for f in (normalize,out_degree,symmetrize)):
        raise ValueError("flags must be boolean")
    kwargs=dict(normed=normalize,use_out_degree=out_degree,symmetrized=symmetrize,
                return_diag=True,copy=True)
    L,d=_laplacian(edge,form="array",**kwargs)
    apply,d2=_laplacian(edge,form="function",**kwargs)
    return L,d,apply(x),d2

__all__=["compare_forms"]
"""
    return {"sparse/__init__.py":b'"""Scoped NumPy graph profile, no sparse-matrix compatibility."""\n',
            "sparse/csgraph/__init__.py":ns.encode(),"sparse/csgraph/_laplacian.py":kernel.encode()}

if __name__=="__main__":
    src,out=map(Path,sys.argv[1:])
    for name,b in generate(src).items():
        dst=out/name;dst.parent.mkdir(parents=True,exist_ok=True)
        compile(b,name,"exec")
        with dst.open("xb") as f:f.write(b)
        print(sha256(b).hexdigest(),name)
