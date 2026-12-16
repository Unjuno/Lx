"""Recreate bounded Fisher exact from source SHA-pinned upstream AST spans."""
import ast
import hashlib
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo, ZIP_STORED

PINNED_SOURCES = {
    "_binomtest.py": "66c0a2c6717e806e51fb6ab102ad841a00e36922eb9e801b6336756eb4c7b42b",
    "_discrete_distns.py": "1f6f84d259fc03524dcf2fa67604de1f658edc9314adf0f5a6880ee44829f2f3",
    "_stats_py.py": "bfd5ab202427ec19ad39a7d985b8fe3a5b283718ae1adec0bd8fc42f605e5988"
}
BASE = "1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362"

def read(source, path):
    data = (source/path).read_bytes()
    if hashlib.sha256(data).hexdigest() != PINNED_SOURCES[path]:
        raise ValueError("unexpected source " + path)
    return data.decode("utf-8")

def subtree(text, node, dedent=0):
    start=min([node.lineno]+[d.lineno for d in getattr(node,"decorator_list",[])])
    lines=text.splitlines(keepends=True)[start-1:node.end_lineno]
    return "".join(line[dedent:] if line.startswith(" "*dedent) else line for line in lines)

def function(tree, name):
    return next(n for n in tree if isinstance(n, ast.FunctionDef) and n.name==name)

def build(base, source):
    if hashlib.sha256(base).hexdigest()!=BASE:
        raise ValueError("unexpected public base ZIP")
    stats=read(source,"_stats_py.py")
    binom=read(source,"_binomtest.py")
    discrete=read(source,"_discrete_distns.py")
    stats_tree=ast.parse(stats).body
    result=next(n for n in stats_tree if isinstance(n,ast.Assign) and any(
        isinstance(t,ast.Name) and t.id=="SignificanceResult" for t in n.targets))
    hypergeom=next(n for n in ast.parse(discrete).body if isinstance(n,ast.ClassDef) and n.name=="hypergeom_gen")
    # The selected function, result type and native scalar kernels use the exact
    # pinned lines. Only the imports and restricted distribution surface are LX.
    program = """import numpy as np
import scipy._external.array_api_extra as xpx
from scipy._lib._bunch import _make_tuple_bunch
from scipy._lib._array_api import xp_capabilities
from scipy.special import _ufuncs as scu
from . import distributions

def _fisher_exact_rxc(table, alternative, method):
    raise NotImplementedError("LX Fisher profile supports 2x2 and method=None only")
"""
    program += "\n" + subtree(stats,result) + "\n"
    program += subtree(binom,function(ast.parse(binom).body,"_binary_search_for_binom_tst"))
    program += "\n_binary_search = _binary_search_for_binom_tst\n\n"
    program += subtree(stats,function(stats_tree,"fisher_exact"))
    # For validated bounded integer parameters, preserve SciPy distribution
    # support semantics without importing the unrelated rv_discrete framework.
    dist = """import numpy as np
from scipy.special import _ufuncs as scu

class _Hypergeom:
"""
    for name in ("_pmf","_cdf","_sf"):
        dist += subtree(discrete,function(hypergeom.body,name))+"\n"
    dist += """    def pmf(self,k,M,n,N):
        lo,hi=max(0,N-(M-n)),min(n,N)
        return np.where((k<lo)|(k>hi),0.,self._pmf(np.clip(k,lo,hi),M,n,N))

    def cdf(self,k,M,n,N):
        lo,hi=max(0,N-(M-n)),min(n,N)
        return np.where(k<lo,0.,np.where(k>=hi,1.,self._cdf(np.clip(k,lo,hi),M,n,N)))

    def sf(self,k,M,n,N):
        lo,hi=max(0,N-(M-n)),min(n,N)
        return np.where(k<lo,1.,np.where(k>=hi,0.,self._sf(np.clip(k,lo,hi),M,n,N)))

hypergeom=_Hypergeom()
"""
    files={"__init__.py": '"""LX profile for the original SciPy 2x2 Fisher test."""\nfrom ._stats_py import fisher_exact\n__all__=["fisher_exact"]\n',
           "_stats_py.py":program,"distributions.py":dist}
    output=BytesIO(base)
    with ZipFile(output,"a") as z:
        names=set(z.namelist())
        for path,value in sorted(files.items()):
            name="scipy/stats/"+path
            if name in names:raise ValueError("cannot replace existing module")
            compile(value,name,"exec")
            info=ZipInfo(name,(1980,1,1,0,0,0));info.create_system=3;info.external_attr=0o100644<<16
            z.writestr(info,value.encode(),compress_type=ZIP_STORED)
    return output.getvalue()

if __name__=="__main__":
    base,source,destination=map(Path,sys.argv[1:])
    data=build(base.read_bytes(),source)
    with destination.open("xb") as f:f.write(data)
    print(hashlib.sha256(data).hexdigest(),len(data))
