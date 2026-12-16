"""Original scikit-fem vector P1 affine plane-strain patch."""
import hashlib,json,sys
from zipfile import ZipFile
import numpy as np
import skfem
from skfem import MeshTri,Basis,ElementTriP1,ElementVector,asm,condense,solve
from skfem.helpers import sym_grad
from skfem.models.elasticity import linear_elasticity,linear_stress
with ZipFile("/work/project.zip") as z:
    raw=z.read("model.json")
digest=hashlib.sha256(raw).hexdigest()
def check(ok):
    if not ok: raise ValueError("invalid bounded plane-strain fixture")
DEPS="/work/dependencies.zip"
with open(DEPS,"rb") as fd:
    check(hashlib.sha256(fd.read(262145)).hexdigest()=="03eae70e883ce797a009e48ca7211bd50b29570018e46b1ffead528e193c0a4e")
check(skfem.__file__.startswith(DEPS+"/skfem/"))
check(len(sys.argv)==2 and sys.argv[1]==digest and 0<len(raw)<=1024)
m=json.loads(raw)
check(set(m)=={"schema","divisions","lambda","mu","gradient"} and m["schema"]=="lx-skfem-elastic-patch-v1")
n,L,G,A=(m[k] for k in ("divisions","lambda","mu","gradient"))
check(type(n) is int and 2<=n<=3 and type(L) in (int,float) and type(G) in (int,float) and 0<L<=10 and 0<G<=10)
check(type(A) is list and len(A)==2 and all(type(r) is list and len(r)==2 and all(type(x) in (int,float) and abs(x)<=.1 for x in r) for r in A))
A=np.asarray(A,dtype=float)
edge=np.linspace(0,1,n+1)
mesh=MeshTri.init_tensor(edge,edge)
basis=Basis(mesh,ElementVector(ElementTriP1()),intorder=2)
K=asm(linear_elasticity(Lambda=L,Mu=G),basis)
rhs=np.zeros(basis.N)
x=np.zeros(basis.N)
x[basis.nodal_dofs]=A@mesh.p
D=basis.get_dofs().all()
u=solve(*condense(K,rhs,x=x,D=D))
r=K@u
s=linear_stress(Lambda=L,Mu=G)(sym_grad(basis.interpolate(u)))
stress=np.moveaxis(s,-2,0).mean(axis=-1)
check(stress.shape==(mesh.nelements,2,2))
out=dict(schema="lx-skfem-elastic-patch-result-v1",skfem="11.0.0",upstream_metadata_version=skfem.__version__,dependency_sha256="03eae70e883ce797a009e48ca7211bd50b29570018e46b1ffead528e193c0a4e",model_sha256=digest,
         points=mesh.p.T.tolist(),triangles=mesh.t.T.tolist(),
         nodal_displacement=u[basis.nodal_dofs].T.tolist(),nodal_force=r[basis.nodal_dofs].T.tolist(),
         stress=stress.tolist(),energy=float(.5*u@r),free_dofs=int(basis.N-len(D)))
print(json.dumps(out,separators=(",",":"),allow_nan=False))
