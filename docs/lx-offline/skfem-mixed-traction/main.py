"""Original scikit-fem mixed Dirichlet/Neumann vector P1 solve."""
import hashlib,json,sys
from zipfile import ZipFile
import numpy as np
import skfem
from skfem import MeshTri,Basis,FacetBasis,ElementTriP1,ElementVector,LinearForm,asm,condense,solve
from skfem.helpers import dot,sym_grad
from skfem.models.elasticity import linear_elasticity,linear_stress
def need(ok):
    if not ok: raise ValueError("invalid bounded mixed traction fixture")
DEPS="/work/dependencies.zip"
D="03eae70e883ce797a009e48ca7211bd50b29570018e46b1ffead528e193c0a4e"
with open(DEPS,"rb") as fd:
    need(hashlib.sha256(fd.read(262145)).hexdigest()==D)
need(skfem.__file__.startswith(DEPS+"/skfem/"))
with ZipFile("/work/project.zip") as z:
    raw=z.read("model.json")
dg=hashlib.sha256(raw).hexdigest()
need(len(sys.argv)==2 and dg==sys.argv[1] and len(raw)<=1024)
m=json.loads(raw)
need(m=={"schema":"lx-skfem-mixed-traction-v1","divisions":[2,4],"lambda":2.5,"mu":1.75,"quad_displacement":[.02,.01]})
L,G=m["lambda"],m["mu"];b,c=m["quad_displacement"]
A=4*G*b+L*(2*b+c); B=2*G*c+L*(2*b+c); C=G*c
def stress(x):
    return np.array([[A*x[0],C*x[1]],[C*x[1],B*x[0]]])
@LinearForm
def body(v,w):
    return -(A+C)*v[0]
@LinearForm
def face(v,w):
    return dot(np.einsum("ij...,j...->i...",stress(w.x),w.n),v)
rows=[]
for n in m["divisions"]:
    e=np.linspace(0,1,n+1); mesh=MeshTri.init_tensor(e,e)
    mesh=mesh.with_boundaries({"left":lambda x:np.isclose(x[0],0),"right":lambda x:np.isclose(x[0],1),
                               "bottom":lambda x:np.isclose(x[1],0),"top":lambda x:np.isclose(x[1],1)})
    el=ElementVector(ElementTriP1()); basis=Basis(mesh,el,intorder=2)
    K=asm(linear_elasticity(Lambda=L,Mu=G),basis)
    rhs=asm(body,basis)
    rhs+=asm(face,FacetBasis(mesh,el,facets=mesh.boundaries["right"],intorder=2))
    rhs+=asm(face,FacetBasis(mesh,el,facets=mesh.boundaries["bottom"],intorder=2))
    rhs+=asm(face,FacetBasis(mesh,el,facets=mesh.boundaries["top"],intorder=2))
    Dofs=basis.get_dofs("left").all()
    u=solve(*condense(K,rhs,D=Dofs)); r=K@u-rhs
    val=u[basis.nodal_dofs].T; nodal=r[basis.nodal_dofs].T
    pts=np.asarray([(x,y) for x in e for y in e])
    need(np.array_equal(mesh.p.T,pts))
    reference=np.column_stack((b*pts[:,0]**2,c*pts[:,0]*pts[:,1]))
    S=linear_stress(Lambda=L,Mu=G)(sym_grad(basis.interpolate(u)))
    # Uniform triangular areas and matching constant strain at all quadrature points.
    sigma=S.mean(axis=(-2,-1))
    rows.append(dict(n=n,u=val.tolist(),clamp_reactions=nodal[pts[:,0]==0].tolist(),
                     resultant=nodal.sum(axis=0).tolist(),mean_stress=sigma.tolist(),
                     residual=float(np.max(np.abs(r[np.setdiff1d(np.arange(basis.N),Dofs)]))),
                     nodal_max_error=float(np.max(np.abs(val-reference))),
                     energy=float(.5*u@(K@u)),work=float(u@rhs),free_dofs=int(basis.N-len(Dofs))))
print(json.dumps(dict(schema="lx-skfem-mixed-traction-result-v1",skfem="11.0.0",
      upstream_metadata_version=skfem.__version__,dependency_sha256=D,model_sha256=dg,rows=rows),
      separators=(",",":"),allow_nan=False))
