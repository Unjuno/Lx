"""Bounded triclinic minimum-image geometry using upstream ASE."""
import hashlib,json,sys
from zipfile import ZipFile
import ase
import numpy as np
from ase.geometry import find_mic
with ZipFile("/work/project.zip") as z:
    raw=z.read("model.json")
digest=hashlib.sha256(raw).hexdigest()
def require(ok):
    if not ok: raise ValueError("invalid bounded lattice fixture")
require(len(sys.argv)==2 and digest==sys.argv[1] and 0<len(raw)<=1024 and ase.__version__=="3.25.0")
m=json.loads(raw)
require(set(m)=={"schema","milli_A_cell","milli_A_vectors","periodicity"} and m["schema"]=="lx-ase-mic-v1")
c,v,p=(m[k] for k in ("milli_A_cell","milli_A_vectors","periodicity"))
require(type(c) is list and len(c)==3 and type(v) is list and 1<=len(v)<=3)
require(all(type(t) is list and len(t)==3 and all(type(x) is int and abs(x)<=10000 for x in t) for t in c+v))
require(c[0][1:]==[0,0] and c[1][2]==0 and all(1000<=c[k][k]<=8000 for k in range(3)))
require(p==[[True,True,True],[True,True,False]] and all(type(x) is bool for row in p for x in row))
c=np.asarray(c,dtype=float)/1000; v=np.asarray(v,dtype=float)/1000
out=[]
for flags in p:
    image,distance=find_mic(v,c,pbc=flags)
    out.append({"pbc":flags,"vectors_A":image.tolist(),"distances_A":distance.tolist()})
print(json.dumps({"schema":"lx-ase-mic-result-v1","ase":ase.__version__,"model_sha256":digest,"results":out},
                 separators=(",",":"),allow_nan=False))
