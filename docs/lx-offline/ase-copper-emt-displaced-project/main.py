"""Displaced periodic Cu/EMT profile using the public upstream ASE API."""
import hashlib,json,os,sys
from zipfile import ZipFile
os.environ["HOME"]="/work"
os.environ["ASE_CONFIG_PATH"]="/work/ase-disabled.ini"
import ase
from ase import Atoms
from ase.calculators.emt import EMT

def require(ok):
    if not ok: raise ValueError("invalid Cu EMT fixture")
def run(raw):
    require(len(raw)<=1024 and ase.__version__=="3.25.0")
    m=json.loads(raw)
    require(set(m)=={"schema","lattice_A","displacement_A"} and m["schema"]=="lx-ase-cu-emt-displaced-v1")
    a=m["lattice_A"]
    delta=m["displacement_A"]
    require(type(a) in (int,float) and 3.5<=a<=3.8)
    require(type(delta) is list and len(delta)==3 and all(type(x) in (int,float) and abs(x)<=.15 for x in delta))
    require(os.path.isdir("/work"))
    out=[]
    for name, displacement in (("baseline",[0,0,0]),("displaced",delta)):
        h=a/2
        atoms=Atoms("Cu2",positions=[[0,0,0],[displacement[0],h+displacement[1],h+displacement[2]]],
                    cell=[[0,a,a],[h,0,h],[h,h,0]],pbc=True)
        atoms.calc=EMT(directory="/work")
        d=Atoms.fromdict(atoms.todict())
        out.append({"case":name,"energy_eV":atoms.get_potential_energy(),
                    "force_eV_per_A":atoms.get_forces().tolist(),
                    "stress_eV_per_A3":atoms.get_stress().tolist(),"volume_A3":d.get_volume(),
                    "structure":{"numbers":d.numbers.tolist(),"positions":d.positions.tolist(),
                                 "cell":d.cell.array.tolist(),"pbc":d.pbc.tolist()}})
    return {"schema":"lx-ase-cu-emt-displaced-result-v1","ase":ase.__version__,"model_sha256":hashlib.sha256(raw).hexdigest(),"results":out}

with ZipFile("/work/project.zip") as z:
    raw=z.read("model.json")
require(len(sys.argv)==2 and sys.argv[1]==hashlib.sha256(raw).hexdigest())
print(json.dumps(run(raw),separators=(",",":"),allow_nan=False))
