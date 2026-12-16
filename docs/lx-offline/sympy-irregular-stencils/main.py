from hashlib import sha256
from zipfile import ZipFile
import json
import sys

from sympy import Rational, __version__
from sympy.calculus.finite_diff import finite_diff_weights

with ZipFile("/work/project.zip") as archive:
    data=archive.read("model.json")
assert sys.argv[1:] == [sha256(data).hexdigest()]
model=json.loads(data)
expected={"schema":"lx-sympy-stencils-1","nodes":[[-2,-1,0,2,4],[-4,-2,0,1,2]]}
assert model==expected and all(type(n) is int for row in model["nodes"] for n in row)
assert __version__=="1.14.0"
results=[]
for row in model["nodes"]:
    w=finite_diff_weights(2,list(map(Rational,row)),Rational(0))
    results.append({"nodes":row,"weights":[[str(x) for x in w[d][-1]] for d in (1,2)]})
print(json.dumps({"results":results,"version":__version__},separators=(",",":")))
