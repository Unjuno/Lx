from hashlib import sha256
from zipfile import ZipFile
import json
import sys

from sympy import Poly, __version__
from sympy.stats import E, Normal

with ZipFile("/work/project.zip") as z:
    raw=z.read("model.json")
assert sys.argv[1:]==[sha256(raw).hexdigest()]
d=json.loads(raw)
assert d=={"schema":"lx-gaussian-calibration-1","cases":[[1,2,-1,1],[0,1,2,3],[0,0,0,1]]}
assert all(type(v) is int for c in d["cases"] for v in c) and __version__=="1.14.0"
results=[]
for i,(mux,sx,muy,sy) in enumerate(d["cases"]):
    try:
        x=Normal("x",mux,sx)
        y=Normal("y",muy,sy)
    except ValueError:
        results.append({"case":i,"rejected":"invalid_normal_scale"})
        continue
    response=x+x*y+y**2
    xmom=[E(x**i) for i in range(5)]
    ymom=[E(y**i) for i in range(5)]
    # Independence makes every bivariate monomial moment a product.
    def mean(expr):
        return sum(c*xmom[a]*ymom[b] for (a,b),c in Poly(expr,x,y).terms())
    m=mean(response)
    results.append({"case":i,"expectation":str(m),"variance":str(mean(response**2)-m**2),
                    "covariance_x":str(mean(response*x)-m*xmom[1]),
                    "covariance_y":str(mean(response*y)-m*ymom[1])})
print(json.dumps({"results":results,"version":__version__},separators=(",",":")))
