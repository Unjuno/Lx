"""Upstream ASE harmonic thermochemistry from supplied mode energies."""
import hashlib,json,sys
from zipfile import ZipFile
import ase
from ase.thermochemistry import HarmonicThermo
with ZipFile("/work/project.zip") as z:
    raw=z.read("model.json")
digest=hashlib.sha256(raw).hexdigest()
def require(ok):
    if not ok: raise ValueError("invalid bounded thermochemistry fixture")
def num(x,l,h): return type(x) in (int,float) and l<=x<=h
require(len(sys.argv)==2 and sys.argv[1]==digest and 0<len(raw)<=1024 and ase.__version__=="3.25.0")
m=json.loads(raw)
require(set(m)=={"schema","potential_eV","modes_eV","temperatures_K","derivative_step_K"} and m["schema"]=="lx-ase-harmonic-thermo-v1")
p,v,temps,h=(m[k] for k in ("potential_eV","modes_eV","temperatures_K","derivative_step_K"))
require(num(p,-5,5) and type(v) is list and len(v)==3 and all(num(x,.01,.3) for x in v))
require(type(temps) is list and 1<=len(temps)<=4 and all(num(t,20,800) for t in temps) and h==.05)
t=HarmonicThermo(vib_energies=v,potentialenergy=p,ignore_imag_modes=False)
U=lambda x:float(t.get_internal_energy(x,verbose=False))
S=lambda x:float(t.get_entropy(x,verbose=False))
F=lambda x:float(t.get_helmholtz_energy(x,verbose=False))
rows=[{"temperature_K":T,"internal_eV":U(T),"entropy_eV_per_K":S(T),"free_eV":F(T),
       "free_lower_eV":F(T-h),"free_upper_eV":F(T+h)} for T in temps]
print(json.dumps({"schema":"lx-ase-harmonic-thermo-result-v1","ase":ase.__version__,"model_sha256":digest,
                  "zpe_eV":float(t.get_ZPE_correction()),"results":rows},separators=(",",":"),allow_nan=False))
