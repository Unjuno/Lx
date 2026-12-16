from hashlib import sha256
from zipfile import ZipFile
import json
import sys
from sympy import Rational, __version__, symbols
from sympy.functions.special.bsplines import bspline_basis_set

with ZipFile("/work/project.zip") as z:
    raw=z.read("model.json")
assert sys.argv[1:]==[sha256(raw).hexdigest()]
d=json.loads(raw)
assert d=={"schema":"lx-cad-spline-1","knots":[0,0,0,0,1,3,4,4,4,4],
           "points":[[0,0],[1,2],[3,1],[4,3],[6,2],[7,0]],
           "samples":["1/2","1","2","3","7/2","-1"],
           "invalid_knots":[0,0,0,0,3,1,4,4,4,4]}
assert __version__=="1.14.0"
def knots(k):
    if any(a>b for a,b in zip(k,k[1:])): return None
    return tuple(k)
assert knots(d["invalid_knots"]) is None
k=knots(d["knots"])
t=symbols("t",real=True)
basis=bspline_basis_set(3,k,t)
der=[f.diff(t) for f in basis]
r=[]
for s in d["samples"]:
    v=Rational(s)
    if not k[0]<v<k[-1]:
        r.append({"t":s,"rejected":"outside_open_parameter_domain"})
        continue
    w=[f.subs(t,v) for f in basis]
    dw=[f.subs(t,v) for f in der]
    coords=lambda weights:[str(sum(p[i]*x for p,x in zip(d["points"],weights))) for i in range(2)]
    r.append({"t":s,"basis":list(map(str,w)),"derivative_basis":list(map(str,dw)),
              "point":coords(w),"tangent":coords(dw)})
print(json.dumps({"results":r,"invalid_knots":"decreasing","version":__version__},separators=(",",":")))
