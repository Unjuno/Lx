"""Symbolic teaching optics: paraxial rays and ideal Gaussian beams."""
import hashlib,json,sys
from zipfile import ZipFile
import sympy as S
import mpmath
from sympy.physics.optics.gaussopt import BeamParameter,FreeSpace,GeometricRay,RayTransferMatrix,ThinLens
with ZipFile("/work/project.zip") as z:
    raw=z.read("model.json")
dg=hashlib.sha256(raw).hexdigest()
def need(ok):
    if not ok:raise ValueError("invalid fixed teaching-optics data")
need(len(sys.argv)==2 and dg==sys.argv[1] and len(raw)<=1024 and S.__version__=="1.14.0" and mpmath.__version__=="1.3.0")
m=json.loads(raw)
need(type(m) is dict and set(m)=={"schema","layouts_milli_m","ray_milli","q_milli_m"} and m["schema"]=="lx-sympy-paraxial-optics-v1")
layout=m["layouts_milli_m"]; ray=m["ray_milli"]; q=m["q_milli_m"]
need(type(layout) is list and 1<=len(layout)<=2 and all(type(v) is list and len(v)==3 and all(type(x) is int and 50<=x<=500 for x in v) for v in layout))
need(all(type(v) is list and len(v)==2 and all(type(x) is int and abs(x)<=100 for x in v) for v in (ray,q)) and q[1]>0)
R=lambda a:S.Rational(a,1000)
geo=GeometricRay(*map(R,ray)); beam=BeamParameter(S.Rational(1,1000000),R(q[0]),z_r=R(q[1]))
enc=lambda a:list(map(str,a.tolist()[0])) if a.rows==1 else [str(a[0]),str(a[1])]
rows=[]
for entry in layout:
    a,f,b=map(R,entry)
    M=FreeSpace(b)*ThinLens(f)*FreeSpace(a)
    out_ray=M*geo; out_beam=M*beam; inverse=RayTransferMatrix(M.inv())
    back_ray=inverse*out_ray; back_beam=inverse*out_beam
    rows.append(dict(layout_milli_m=entry,ABCD=[[str(v) for v in row] for row in M.tolist()],determinant=str(M.det()),
                    ray=enc(out_ray),beam_q=[str(out_beam.z),str(out_beam.z_r)],
                    reconstructed_ray=enc(back_ray),reconstructed_q=[str(back_beam.z),str(back_beam.z_r)]))
print(json.dumps(dict(schema="lx-sympy-paraxial-optics-result-v1",sympy=S.__version__,mpmath=mpmath.__version__,model_sha256=dg,
                 rows=rows),separators=(",",":"),allow_nan=False))
