from hashlib import sha256
from zipfile import ZipFile
import json
import sys

from sympy import Poly, QQ, __version__, groebner, symbols

with ZipFile("/work/project.zip") as z:
    data=z.read("model.json")
assert sys.argv[1:] == [sha256(data).hexdigest()]
model=json.loads(data)
assert model=={"schema":"lx-principal-invariants-1","invariants":[[7,10],[6,9],[2,5]]}
assert all(type(n) is int for row in model["invariants"] for n in row)
assert __version__=="1.14.0"
x,y=symbols("x y")
runs=[]
for trace,det in model["invariants"]:
    G=groebner([x+y-trace,x*y-det],x,y,domain=QQ,order="lex")
    eliminants=[p.as_expr() for p in G.polys if not p.as_expr().has(x)]
    assert len(eliminants)==1
    p=Poly(eliminants[0],y)
    real=p.real_roots(multiple=False)
    runs.append({"invariants":[trace,det],"eliminant":list(map(str,p.all_coeffs())),
                 "roots":[[str(r),int(m)] for r,m in real],
                 "basis_reductions":[str(G.reduce(expr)[1]) for expr in (x+y-trace,x*y-det)]})
print(json.dumps({"results":runs,"version":__version__},separators=(",",":")))
