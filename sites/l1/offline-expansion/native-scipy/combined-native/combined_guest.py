"""One local, fixed-input SciPy runtime composition check."""
import _imp
import json
import numpy as np
import scipy

assert scipy.__version__ == "1.18.1" and np.__version__ == "2.5.4"

def emit(phase, **record):
    print(json.dumps({"phase":phase,**record},allow_nan=False,sort_keys=True,separators=(",",":")),flush=True)

def pairs(x):
    return [[float(z.real),float(z.imag)] for z in x]

emit("versions",scipy=scipy.__version__,numpy=np.__version__)
from scipy.optimize import linprog
assert _imp.is_builtin("scipy.optimize._highspy._core")==1
assert _imp.is_builtin("scipy.optimize._highspy._highs_options")==1
lp = linprog([-3.,-2.],A_ub=[[1.,1.],[2.,1.],[1.,3.]],b_ub=[5.,8.,12.],
             bounds=(0,None),method="highs")
emit("lp",backend="built-in",success=bool(lp.success),status=int(lp.status),
     x=lp.x.tolist() if lp.x is not None else None,fun=float(lp.fun) if lp.fun is not None else None,
     slack=lp.slack.tolist() if lp.slack is not None else None)

from scipy.fft import fft, ifft
import scipy.fft._duccfft.pyduccfft as ducc
assert ducc.__spec__.origin=="built-in"
input_forward=np.asarray([2-1j,-1+3j,4+0j,-2j],dtype=np.complex128)
input_inverse=np.asarray([4+0j,4j,-4+0j,-4j],dtype=np.complex128)
frequency=fft(input_forward,norm="backward",workers=1)
emit("fft",backend=ducc.__spec__.origin,norm="backward",workers=1,
     forward=pairs(frequency),inverse=pairs(ifft(input_inverse,norm="backward",workers=1)),
     roundtrip=pairs(ifft(frequency,norm="backward",workers=1)))

from scipy.spatial import _ckdtree,cKDTree
assert _ckdtree.__spec__.origin=="built-in" and cKDTree is _ckdtree.cKDTree
points=((0,0),(2,0),(0,2),(-2,0),(0,-2),(5,5),(3,-2))
tree=cKDTree(points,leafsize=2)
assert tree.size>1
rows=[]
for name,q,k in (("unique-k3",(4,3),3),("tie-k3",(0,0),3),("tie-k5",(0,0),5)):
    d,i=tree.query(q,k=k,p=2.,eps=0.,workers=1)
    rows.append({"name":name,"indices":[int(j) for j in i],"distances":[float(x) for x in d]})
emit("knn",backend=_ckdtree.__spec__.origin,m=int(tree.m),n=int(tree.n),leafsize=int(tree.leafsize),
     p=2.,eps=0.,workers=1,rows=rows)
