"""ASE EMT finite-strain shear response of primitive FCC copper."""
import hashlib,json,os,sys
from zipfile import ZipFile
os.environ["HOME"]="/work"
os.environ["ASE_CONFIG_PATH"]="/work/ase-disabled.ini"
import ase
from ase import Atoms
from ase.calculators.emt import EMT
def require(ok):
    if not ok: raise ValueError("invalid shear fixture")
with ZipFile("/work/project.zip") as z:
    raw=z.read("model.json")
digest=hashlib.sha256(raw).hexdigest()
require(len(sys.argv)==2 and sys.argv[1]==digest and 0<len(raw)<=1024 and ase.__version__=="3.25.0")
m=json.loads(raw);require(set(m)=={"schema","lattice_A","strain_steps"} and m["schema"]=="lx-ase-cu-shear-v1")
a=m["lattice_A"];steps=m["strain_steps"]
require(type(a) in (int,float) and 3.55<=a<=3.62 and steps==[.01,.005] and os.path.isdir("/work"))
h=a/2
out=[]
for g in (0,-steps[0],steps[0],-steps[1],steps[1]):
    cell=[[g*h,h,h],[h,0,h],[h+g*h,h,0]]
    at=Atoms("Cu",positions=[[0,0,0]],cell=cell,pbc=True)
    at.calc=EMT(directory="/work")
    out.append({"strain":g,"cell":at.cell.array.tolist(),"volume_A3":at.get_volume(),
                "energy_eV":float(at.get_potential_energy()),"stress_eV_per_A3":at.get_stress().tolist(),
                "force_eV_per_A":at.get_forces()[0].tolist()})
print(json.dumps({"schema":"lx-ase-cu-shear-result-v1","ase":ase.__version__,"model_sha256":digest,"results":out},
                 separators=(",",":"),allow_nan=False))
