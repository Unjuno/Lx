"""Original fixed three-level Poisson experiment for the unit square."""
import importlib.metadata as md
import json
import numpy as np
import scipy
from skfem import MeshTri, Basis, ElementTriP1, asm, condense, solve, LinearForm, Functional
from skfem.models.poisson import laplace

if md.version("scikit-fem") != "11.0.0":
    raise ValueError("unexpected scikit-fem version")

@LinearForm
def load(v,w):
    return 2*np.pi**2*np.sin(np.pi*w.x[0])*np.sin(np.pi*w.x[1])*v

@Functional
def err(w):
    return (w.uh-np.sin(np.pi*w.x[0])*np.sin(np.pi*w.x[1]))**2

rows=[]
for n in (3,4,5):
    b=Basis(MeshTri().refined(n),ElementTriP1(),intorder=5)
    A=asm(laplace,b); f=asm(load,b); D=b.get_dofs()
    u=solve(*condense(A,f,D=D)); free=b.complement_dofs(D)
    h=2**(-n)
    probes=[]
    for x,y in ((0.5,0.5),(0.25,0.5),(h,1-h)):
        idx=np.flatnonzero((b.doflocs[0]==x)&(b.doflocs[1]==y))
        if len(idx)!=1:raise ValueError("probe point mismatch")
        probes.append(float(u[idx[0]]))
    rows.append({"refinement":n,"dofs":int(b.N),"probes":probes,
                  "l2_error":float(np.sqrt(err.assemble(b,uh=b.interpolate(u)))),
                  "relative_residual":float(np.linalg.norm((A@u-f)[free])/np.linalg.norm(f[free]))})
errors=[r["l2_error"] for r in rows]
ratios=(np.array(errors[:-1])/errors[1:]).tolist()
if errors[-1]>=0.002 or min(ratios)<=3.3 or max(x["relative_residual"] for x in rows)>=1e-9:
    raise ValueError("original convergence conditions not met")
print(json.dumps({"schema":1,"case":"poisson-fem","scikit-fem":md.version("scikit-fem"),
                  "numpy":np.__version__,"scipy":scipy.__version__,"rows":rows,"ratios":ratios},
                 sort_keys=True,separators=(",",":"),allow_nan=False))
