"""Execute genuine ASE 3.25.0 in memory using a data-only project fixture."""
import hashlib,json,sys
from zipfile import ZipFile
import os
# Use only the existing read-only project mount; never read a host ASE config.
os.environ["HOME"]="/work"
os.environ["ASE_CONFIG_PATH"]="/work/ase-disabled.ini"
import numpy as np
import ase
from ase import Atoms
from ase.calculators.lj import LennardJones

def require(ok):
    if not ok:
        raise ValueError("invalid ASE fixture")
def run(raw):
    require(len(raw)<=4096 and ase.__version__=="3.25.0")
    m=json.loads(raw)
    require(set(m)=={"schema","cases"} and m["schema"]=="lx-ase-argon-v1")
    require(1<=len(m["cases"])<=2)
    rows=[]
    for case in m["cases"]:
        require(set(case)=={"positions"} and len(case["positions"])==2)
        require(all(type(v) in (int,float) and abs(v)<=5 for p in case["positions"] for v in p))
        p=np.array(case["positions"],dtype=float)
        require(p.shape==(2,3) and 3.3<=np.linalg.norm(p[1]-p[0])<=5)
        a=Atoms("Ar2",positions=p,cell=[20,20,20],pbc=False)
        if not os.path.isdir("/work"):
            raise RuntimeError("ASE project preopen is not a directory")
        a.calc=LennardJones(epsilon=.0103,sigma=3.4,rc=10.2,smooth=False,directory="/work")
        e=float(a.get_potential_energy())
        f=a.get_forces()
        b=Atoms.fromdict(a.todict())
        s={"numbers":b.get_atomic_numbers().tolist(),"positions":b.get_positions().tolist(),
           "cell":b.cell.array.tolist(),"pbc":b.pbc.tolist()}
        require(np.isfinite(e) and np.isfinite(f).all())
        rows.append({"energy_eV":e,"forces_eV_per_A":f.tolist(),"structure":s})
    return {"schema":"lx-ase-result-v1","model_sha256":hashlib.sha256(raw).hexdigest(),
            "ase":ase.__version__,"calculator":LennardJones.__module__,"results":rows}

if __name__=="__main__":
    with ZipFile("/work/project.zip") as z, z.open("model.json") as src:
        raw=src.read(4097)
    require(sys.argv[1:]==[hashlib.sha256(raw).hexdigest()])
    result=json.dumps(run(raw),separators=(",",":"),allow_nan=False)
    require(len(result)+1<=3900)
    print(result)
