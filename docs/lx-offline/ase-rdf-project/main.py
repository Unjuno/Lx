"""Original ASE periodic species-resolved radial statistics."""
import hashlib,json,sys
from zipfile import ZipFile
import numpy as np
import ase
from ase import Atoms
from ase.geometry.rdf import get_rdf
with ZipFile("/work/project.zip") as z:
    raw=z.read("model.json")
digest=hashlib.sha256(raw).hexdigest()
def require(ok):
    if not ok: raise ValueError("invalid bounded RDF fixture")
require(len(sys.argv)==2 and sys.argv[1]==digest and 0<len(raw)<=1024 and ase.__version__=="3.25.0")
m=json.loads(raw)
require(set(m)=={"schema","cell_milli_A","positions_milli_A","atomic_numbers","rmax_milli_A","bins"} and m["schema"]=="lx-ase-rdf-v1")
L,rmax,n,pos,Z=(m[k] for k in ("cell_milli_A","rmax_milli_A","bins","positions_milli_A","atomic_numbers"))
require(type(L) is int and 6000<=L<=12000 and type(rmax) is int and 1000<=2*rmax<=L and type(n) is int and 2<=n<=8)
require(type(pos) is list and type(Z) is list and 3<=len(Z)==len(pos)<=6)
require(all(type(x) is int and x in (8,14) for x in Z) and all(Z.count(x)>=2 for x in (8,14)))
require(all(type(v) is list and len(v)==3 and all(type(x) is int and 0<=x<L for x in v) for v in pos))
require(len({tuple(x) for x in pos})==len(pos))
a=Atoms(numbers=Z,positions=np.asarray(pos)/1000,cell=[L/1000]*3,pbc=True)
gvol=a.get_volume()
edges=np.linspace(0,rmax/1000,n+1)
shell=4*np.pi*np.diff(edges**3)/3
out=[]
for label,pair in [("all",None),("Si-O",(14,8)),("O-Si",(8,14)),("Si-Si",(14,14)),("O-O",(8,8))]:
    rdf,mids=get_rdf(a,rmax=rmax/1000,nbins=n,elements=pair)
    # ASE 3.25 partial RDF uses total N/V (not target_species/V) when
    # integrating g(r) to the number of target neighbors per central atom.
    coordination=np.cumsum(rdf*shell*len(a)/gvol)
    out.append({"type":label,"centers_A":mids.tolist(),"rdf":rdf.tolist(),"coordination":coordination.tolist()})
print(json.dumps({"schema":"lx-ase-rdf-result-v1","ase":ase.__version__,"model_sha256":digest,
                  "volume_A3":float(gvol),"rows":out},separators=(",",":"),allow_nan=False))
