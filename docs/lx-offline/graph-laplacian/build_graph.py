"""Recover unchanged SciPy bounded graph Laplacian kernels."""
import ast
from hashlib import sha256
from pathlib import Path
import sys
from io import BytesIO
from zipfile import ZipFile, ZipInfo, ZIP_STORED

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

REPLACED={
 "sparse/__init__.py":"b74dd4da3bcbfcd955f62ada2de00a75da90aac35397f915361c1a60ca71e674",
 "sparse/csgraph/__init__.py":"ce7ac4778f0914b76571ebe5f0814348cd74e1897562f5c2d0efdff0e516013b",
 "sparse/csgraph/_laplacian.py":"d542baff9575532b96c1ea02f3142c15ae56a108ec8aba3faf636e4f4ad3f655",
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
