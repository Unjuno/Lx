"""Read and write a bounded, data-only POSCAR through official ASE."""
import hashlib,io,json,os,sys
from zipfile import ZipFile
os.environ["HOME"]="/work"
os.environ["ASE_CONFIG_PATH"]="/work/ase-disabled.ini"
import ase
from ase.io.vasp import read_vasp,write_vasp
def need(ok):
    if not ok: raise ValueError("invalid bounded POSCAR")
with ZipFile("/work/project.zip") as z:
    raw=z.read("POSCAR.txt")
digest=hashlib.sha256(raw).hexdigest()
need(len(sys.argv)==2 and digest==sys.argv[1] and 0<len(raw)<=1024 and ase.__version__=="3.25.0")
text=raw.decode("ascii")
lines=text.strip().splitlines()
# Explicit VASP5 species and counts prohibit external POTCAR/OUTCAR discovery.
need(len(lines)==12 and lines[5].split()==["Si","O"] and lines[6].split()==["2","1"]
     and lines[7].lower()=="selective dynamics" and lines[8].lower()=="direct")
def view(a):
    need(len(a)==3)
    return {"numbers":a.numbers.tolist(),"positions":a.positions.tolist(),"fractional":a.get_scaled_positions(wrap=False).tolist(),
            "cell":a.cell.array.tolist(),"volume_A3":a.get_volume(),"pbc":a.pbc.tolist(),
            "constraints":[c.todict() for c in a.constraints]}
a=read_vasp(io.StringIO(text))
c=io.StringIO();write_vasp(c,a,direct=False,sort=False,vasp5=True)
b=read_vasp(io.StringIO(c.getvalue()))
d=io.StringIO();write_vasp(d,b,direct=True,sort=False,vasp5=True)
e=read_vasp(io.StringIO(d.getvalue()))
print(json.dumps({"schema":"lx-ase-poscar-result-v1","ase":ase.__version__,"input_sha256":digest,
    "original":view(a),"cartesian":c.getvalue(),"cartesian_readback":view(b),"direct":d.getvalue(),
    "direct_readback":view(e)},separators=(",",":"),allow_nan=False))
