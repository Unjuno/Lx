"""Genuine ASE reciprocal-space sampling; no electronic solver."""
import hashlib,json,sys
from zipfile import ZipFile
import numpy as np
import ase
from ase.dft.kpoints import monkhorst_pack,get_monkhorst_pack_size_and_offset,kpoint_convert
with ZipFile("/work/project.zip") as z:
    raw=z.read("model.json")
digest=hashlib.sha256(raw).hexdigest()
def require(ok):
    if not ok: raise ValueError("invalid bounded reciprocal-grid fixture")
require(len(sys.argv)==2 and sys.argv[1]==digest and 0<len(raw)<=1024 and ase.__version__=="3.25.0")
m=json.loads(raw)
require(set(m)=={"schema","milli_A_cell","grid","offset_numerators_over_24"} and m["schema"]=="lx-ase-kgrid-v1")
n=m["grid"]; c=m["milli_A_cell"];o=m["offset_numerators_over_24"]
require(type(n) is list and len(n)==3 and all(type(x) is int for x in n) and 3<=n[0]<=4 and 3<=n[1]<=6 and n[2]==1)
require(type(c) is list and len(c)==3 and all(type(r) is list and len(r)==3 and all(type(x) is int and abs(x)<=20000 for x in r) for r in c))
require(c[0][1:]==[0,0] and c[1][2]==0 and c[2][:2]==[0,0] and all(1000<=c[i][i]<=20000 for i in range(3)))
require(type(o) is list and len(o)==3 and all(type(x) is int and abs(x)<=3 for x in o) and o[2]==0)
base=monkhorst_pack(n)
shifted=base+np.asarray(o,dtype=float)/24
n1,o1=get_monkhorst_pack_size_and_offset(shifted)
cell=np.asarray(c,dtype=float)/1000
cart=kpoint_convert(cell,skpts_kc=shifted)
back=kpoint_convert(cell,ckpts_kv=cart)
phase=2*np.pi*shifted
band=np.cos(phase[:,0])+0.5*np.cos(phase[:,1])+0.25*np.cos(phase[:,0]+phase[:,1])
print(json.dumps({"schema":"lx-ase-kgrid-result-v1","ase":ase.__version__,"model_sha256":digest,
    "grid":n1.tolist(),"offset":o1.tolist(),"scaled":shifted.tolist(),"cart_A_inv":cart.tolist(),
    "inverse_max_abs":float(np.max(np.abs(back-shifted))),"base_inversion_max_abs":float(np.max(np.abs(base+base[::-1]))),
    "toy_mean":float(np.mean(band)),"toy_second":float(np.mean(band**2))},separators=(",",":"),allow_nan=False))
