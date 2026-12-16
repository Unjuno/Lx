from fractions import Fraction as F
from math import factorial
from pathlib import Path
import json
import sys

def check(path):
    out=json.loads(Path(path).read_bytes())
    expected=[[-2,-1,0,2,4],[-4,-2,0,1,2]]
    assert out["version"]=="1.14.0"
    assert len(out["results"])==2
    result=[]
    for row, nodes in zip(out["results"],expected):
        assert row["nodes"]==nodes and len(row["weights"])==2
        checks=[]
        for d, raw in zip((1,2),row["weights"]):
            w=list(map(F,raw)); assert len(w)==5
            # Vandermonde moment identity uniquely determines each stencil.
            moments=[sum(wi*x**k for wi,x in zip(w,nodes)) for k in range(7)]
            assert moments[:5]==[factorial(d) if k==d else 0 for k in range(5)]
            # p(x)=product (x-x_i)=x^5+... ; p(x) and x*p(x) vanish at the nodes.
            # Derivatives of remainders x^5-p and x^6-(x-p4)*p determine moments.
            poly=[1]
            for x in nodes:
                nxt=[0]*(len(poly)+1)
                for i,c in enumerate(poly):
                    nxt[i]-=x*c; nxt[i+1]+=c
                poly=nxt
            hi=[-factorial(d)*poly[d],factorial(d)*(poly[4]*poly[d]-poly[d-1])]
            assert moments[5:]==hi
            checks.append(list(map(str,moments)))
        result.append(checks)
    print(json.dumps({"moments":result},separators=(",",":")))

check(sys.argv[1])
