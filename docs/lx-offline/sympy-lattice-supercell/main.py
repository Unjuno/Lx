from hashlib import sha256
from zipfile import ZipFile
import json
import sys

from sympy import Matrix, ZZ, __version__
from sympy.matrices.normalforms import smith_normal_form

with ZipFile("/work/project.zip") as z:
    data=z.read("model.json")
assert sys.argv[1:] == [sha256(data).hexdigest()]
model=json.loads(data)
expected=[[[2,2,0],[0,4,4],[0,0,8]],[[3,1,0],[1,3,1],[0,1,3]]]
assert model=={"schema":"lx-supercell-1","cells":expected}
assert all(type(x) is int for mat in model["cells"] for row in mat for x in row)
assert __version__=="1.14.0"
results=[]
for cell in model["cells"]:
    A=Matrix(cell)
    S=smith_normal_form(A,domain=ZZ)
    results.append({"basis":cell,"volume_ratio":abs(int(A.det())),
                    "smith_diagonal":[abs(int(S[i,i])) for i in range(3)],
                    "off_diagonal":[int(S[i,j]) for i in range(3) for j in range(3) if i!=j]})
print(json.dumps({"results":results,"version":__version__},separators=(",",":")))
