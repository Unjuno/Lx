"""Original ASE Gaussian DOS on fixed recorded-like eigenvalues."""
import hashlib,json,sys
from zipfile import ZipFile
import os
os.environ["HOME"]="/work"
os.environ["ASE_CONFIG_PATH"]="/work/ase-disabled.ini"
import numpy as np
import ase
from ase import Atoms
from ase.calculators.singlepoint import SinglePointDFTCalculator,arrays_to_kpoints
from ase.dft.dos import DOS
from scipy.integrate import trapezoid
def require(ok):
    if not ok: raise ValueError("invalid bounded DOS fixture")
with ZipFile("/work/project.zip") as z:
    raw=z.read("model.json")
digest=hashlib.sha256(raw).hexdigest()
require(len(sys.argv)==2 and sys.argv[1]==digest and 0<len(raw)<=1024 and ase.__version__=="3.25.0")
m=json.loads(raw)
require(set(m)=={"schema","weights","levels_eV","fermi_eV","width_eV","sample_indices"} and m["schema"]=="lx-ase-spin-dos-v1")
def num(x,l,h): return type(x) in (int,float) and l<=x<=h
def vec(x,n,l,h): return type(x) is list and len(x)==n and all(num(v,l,h) for v in x)
weights,levels,fermi,width,idx=(m[k] for k in ("weights","levels_eV","fermi_eV","width_eV","sample_indices"))
require(vec(weights,2,0,1) and abs(sum(weights)-1)<1e-12 and vec(fermi,2,-1,1) and num(width,.25,.5))
require(type(levels) is list and len(levels)==2 and all(type(spin) is list and len(spin)==2 and all(vec(k,2,-1.5,1.5) for k in spin) for spin in levels))
require(type(idx) is list and 1<=len(idx)<=12 and all(type(x) is int and 0<=x<=1024 for x in idx) and len(set(idx))==len(idx))
eps=np.asarray(levels,dtype=float)
points=arrays_to_kpoints(eps,np.zeros_like(eps),weights)
calc=SinglePointDFTCalculator(Atoms("Si"),efermi=fermi,kpts=points)
dos=DOS(calc,width=width,window=(-5,5),npts=1025)
energy=dos.get_energies()
rows=[dos.get_dos(spin=0),dos.get_dos(spin=1),dos.get_dos()]
out={"schema":"lx-ase-spin-dos-result-v1","ase":ase.__version__,"model_sha256":digest,
     "points":len(energy),"sample_indices":idx,"sample_eV":energy[idx].tolist(),
     "rows":[{"samples":row[idx].tolist(),"moments":[float(trapezoid(row*energy**k,x=energy)) for k in range(3)]} for row in rows],
     "spin_sum_max_abs":float(np.max(np.abs(rows[2]-rows[0]-rows[1])))}
print(json.dumps(out,separators=(",",":"),allow_nan=False))
