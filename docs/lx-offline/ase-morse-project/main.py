"""Original ASE MorsePotential on a bounded, nonperiodic dimer."""
import hashlib,json,os,sys
from zipfile import ZipFile
os.environ["HOME"]="/work"
os.environ["ASE_CONFIG_PATH"]="/work/ase-disabled.ini"
import ase
from ase import Atoms
from ase.calculators.morse import MorsePotential
def require(ok):
    if not ok: raise ValueError("invalid Morse dimer fixture")
with ZipFile("/work/project.zip") as z:
    raw=z.read("model.json")
digest=hashlib.sha256(raw).hexdigest()
require(len(sys.argv)==2 and digest==sys.argv[1] and 0<len(raw)<=1024 and ase.__version__=="3.25.0")
m=json.loads(raw)
require(set(m)=={"schema","epsilon_eV","r0_A","rho0","distances_A"} and m["schema"]=="lx-ase-morse-v1")
require(type(m["distances_A"]) is list and 3<=len(m["distances_A"])<=6 and os.path.isdir("/work"))
def num(x,l,h): return type(x) in (int,float) and l<=x<=h
eps,r0,rho=m["epsilon_eV"],m["r0_A"],m["rho0"]
require(num(eps,.1,1) and num(r0,1.5,2.5) and num(rho,1,5))
out=[]
for r in m["distances_A"]:
    require(num(r,1,8))
    atoms=Atoms("Ar2",positions=[[0,0,0],[r,0,0]],cell=[20,20,20],pbc=False)
    atoms.calc=MorsePotential(epsilon=eps,r0=r0,rho0=rho,rcut1=1.9,rcut2=2.7,directory="/work")
    out.append({"r_A":r,"energy_eV":float(atoms.get_potential_energy()),"forces_eV_per_A":atoms.get_forces().tolist()})
print(json.dumps({"schema":"lx-ase-morse-result-v1","ase":ase.__version__,"model_sha256":digest,"results":out},
                 separators=(",",":"),allow_nan=False))
