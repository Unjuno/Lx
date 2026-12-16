"""Fixed coupled Lagrangian; data inputs are bounded integer tuples only."""
import hashlib,json,sys
from zipfile import ZipFile
import sympy as S
import mpmath
from sympy.physics.mechanics import dynamicsymbols,LagrangesMethod
with ZipFile("/work/project.zip") as z:
    raw=z.read("model.json")
dg=hashlib.sha256(raw).hexdigest()
def require(ok):
    if not ok:raise ValueError("invalid bounded mechanics fixture")
require(len(sys.argv)==2 and dg==sys.argv[1] and len(raw)<=1024 and S.__version__=="1.14.0" and mpmath.__version__=="1.3.0")
m=json.loads(raw)
require(type(m) is dict and set(m)=={"schema","samples"} and m["schema"]=="lx-sympy-coupled-mechanics-v1")
samples=m["samples"]
require(type(samples) is list and 1<=len(samples)<=3 and all(type(r) is list and len(r)==5 and
        all(type(v) is int and abs(v)<=16 for v in r) and 1<=r[4]<=16 for r in samples))
x,y=dynamicsymbols("x y")
dx,dy=dynamicsymbols("x y",1)
Fx,Fy,qx,qy,l=S.symbols("Fx Fy qx qy lambda")
R=S.Rational
kin=dx**2+R(3,2)*dy**2+R(1,2)*dx*dy
potential=2*x**2+R(5,2)*y**2+R(1,2)*(x-y)**2+R(1,2)*x**4
mdl=LagrangesMethod(kin-potential+Fx*x+Fy*y,[x,y])
eq=mdl.form_lagranges_equations()
mass=mdl.mass_matrix
force=mdl.forcing.subs({x:qx,y:qy})
stiff=-force.jacobian([qx,qy]).subs({qx:0,qy:0})
poly=S.Poly((stiff-l*mass).det(),l)
enc=lambda z:[[str(x) for x in row] for row in z.tolist()]
F=[[[list(p),str(c)] for p,c in S.Poly(t,qx,qy,Fx,Fy).terms()] for t in force]
rows=[]
for a,b,c,d,n in samples:
    vars=dict(zip((qx,qy,Fx,Fy),(R(v,n) for v in (a,b,c,d))))
    r=force.subs(vars); accel=mass.inv()*r
    rows.append(dict(forcing=list(map(str,r)),acceleration=list(map(str,accel)),
                     residual=list(map(str,mass*accel-r))))
out=dict(schema="lx-sympy-coupled-mechanics-result-v1",sympy=S.__version__,mpmath=mpmath.__version__,
         model_sha256=dg,mass=enc(mass),stiff=enc(stiff),forcing=F,normal_polynomial=list(map(str,poly.all_coeffs())),
         rows=rows,lagrange_equation_count=len(eq))
print(json.dumps(out,separators=(",",":"),allow_nan=False))
