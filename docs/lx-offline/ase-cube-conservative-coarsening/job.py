import hashlib,io,json,math,os,re
from pathlib import Path
from zipfile import ZipFile
if Path("/work/project.zip").is_file():
    # This read-only guest has no system HOME or user ASE configuration.
    os.environ["HOME"]="/work"
    os.environ["ASE_CONFIG_PATH"]="/work/ase-disabled.ini"
import numpy as np
import ase
from ase.units import Bohr
from cube_stream import read_cube,write_cube
def require(ok):
    if not ok: raise ValueError("outside bounded LX Cube dialect")

def guard(raw):
    require(0<len(raw)<=2048 and raw.endswith(b"\n") and b"\r" not in raw)
    s=raw.decode("ascii")
    lines=s.splitlines()
    require(len(lines)>=9 and lines[0]=="LX conservative density grid" and lines[1]=="OUTER LOOP: X, MIDDLE LOOP: Y, INNER LOOP: Z")
    heads=[line.split() for line in lines[2:8]]
    require([len(x) for x in heads]==[4,4,4,4,5,5])
    require([h[0] for h in heads]==["2","4","4","3","8","1"])
    require(all(re.fullmatch(r"-?[0-9]+(?:\.[0-9]{1,6})?",v) for h in heads for v in h))
    require(all(abs(float(v))<=4 for h in heads for v in h[1:]))
    require([list(map(float,h[1:])) for h in heads[1:4]]==[[.5,.125,0],[0,.75,.125],[0,0,.5]])
    require(heads[4][1]==heads[5][1]=="0")
    vals=s.splitlines()[8:]
    flat=" ".join(vals).split()
    require(len(flat)==48 and all(re.fullmatch(r"[0-9](?:\.[0-9]{1,6})?",v) for v in flat))
    require(all(float(v)<=7 and float(v)*8==int(float(v)*8) for v in flat))
    return s

def process(raw):
    text=guard(raw)
    d=read_cube(io.StringIO(text))
    a=d["data"]
    require(a.shape==(4,4,3) and a.dtype.kind=="f" and d["atoms"].numbers.tolist()==[8,1])
    b=a.reshape(2,2,2,2,3).mean(axis=(1,3))
    out=io.StringIO()
    write_cube(out,d["atoms"],b,d["origin"],comment="LX conservative 2x2 density coarsening")
    result=out.getvalue()
    after=read_cube(io.StringIO(result))
    require(np.array_equal(after["data"],b))
    require(np.allclose(after["spacing"],d["spacing"]*np.array([2,2,1])[:,None],rtol=1e-12,atol=1e-12))
    require(np.allclose(d["atoms"].positions,after["atoms"].positions,rtol=1e-12,atol=1e-12))
    require(np.allclose(d["origin"],after["origin"],rtol=1e-12,atol=1e-12))
    volume=abs(float(np.dot(d["spacing"][0]/Bohr,np.cross(d["spacing"][1]/Bohr,d["spacing"][2]/Bohr))))
    require(math.isclose(float(a.sum())*volume,float(b.sum())*volume*4,rel_tol=1e-12,abs_tol=1e-12))
    return dict(input_sha256=hashlib.sha256(raw).hexdigest(),output_sha256=hashlib.sha256(result.encode()).hexdigest(),
                input_shape=list(a.shape),output_shape=list(b.shape),sum_electrons=float(a.sum())*volume,
                ase=ase.__version__,cube=result)

if __name__=="__main__":
    project=Path("/work/project.zip")
    if project.is_file():
        with ZipFile(project) as z, z.open("source.txt") as f: raw=f.read(2049)
    else: raw=Path("source.txt").read_bytes()
    print(json.dumps(process(raw),sort_keys=True,separators=(",",":")))
