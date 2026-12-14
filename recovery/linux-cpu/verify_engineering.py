"""Fixed synthetic engineering computations through the reviewed CPU ledger."""
import argparse
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"dispatch"))
from linux_cpu_engineering import EngineeringLedger,VARIANT
from linux_cpu_portable import prepare_plan,run,SCOPE
from linux_cpu import Ledger,PROFILE,digest

# Every scientific case checks its own analytic or independently specified
# reference; the host recovers and checks the actual emitted numerical data.
POISSON="""import json,numpy as np
from skfem import MeshTri,Basis,ElementTriP1,asm,condense,solve,LinearForm,Functional
from skfem.models.poisson import laplace
@LinearForm
def load(v,w):
    return 2*np.pi**2*np.sin(np.pi*w.x[0])*np.sin(np.pi*w.x[1])*v
@Functional
def err(w):
    return (w.uh-np.sin(np.pi*w.x[0])*np.sin(np.pi*w.x[1]))**2
errors=[];sizes=[];residuals=[]
for n in (3,4,5):
    b=Basis(MeshTri().refined(n),ElementTriP1(),intorder=5)
    A=asm(laplace,b);f=asm(load,b);D=b.get_dofs()
    u=solve(*condense(A,f,D=D));free=b.complement_dofs(D)
    errors.append(float(np.sqrt(err.assemble(b,uh=b.interpolate(u)))))
    sizes.append(int(b.N))
    residuals.append(float(np.linalg.norm((A@u-f)[free])/np.linalg.norm(f[free])))
ratios=(np.array(errors[:-1])/errors[1:]).tolist()
assert errors[-1]<0.002 and min(ratios)>3.3 and max(residuals)<1e-9
metrics={'dofs':sizes,'l2_errors':errors,'refinement_ratios':ratios,'relative_residuals':residuals}
"""
CASES=[
 ("poisson-fem",POISSON),
 ("meshio","""import numpy as np,meshio
points=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
cells=[('triangle',np.array([[0,1,2]],dtype=int))]
p='/tmp/mesh.vtu'
meshio.write(p,meshio.Mesh(points,cells,point_data={'temperature':np.array([1.,2.,3.])}))
m=meshio.read(p)
assert np.array_equal(m.cells_dict['triangle'],cells[0][1]) and np.allclose(m.points,points)
assert np.allclose(m.point_data['temperature'],[1,2,3])
metrics={'points':len(m.points),'triangles':len(m.cells_dict['triangle']),'field_sum':float(m.point_data['temperature'].sum())}
"""),
 ("pyamg","""import numpy as np,pyamg
A=pyamg.gallery.poisson((64,64),format='csr')
truth=np.ones(A.shape[0]);b=A@truth
ml=pyamg.smoothed_aggregation_solver(A)
x=ml.solve(b,tol=1e-10,maxiter=100)
r=float(np.linalg.norm(A@x-b)/np.linalg.norm(b))
assert r<1e-9 and np.max(np.abs(x-truth))<1e-7
metrics={'unknowns':A.shape[0],'relative_residual':r,'max_solution_error':float(np.max(np.abs(x-truth)))}
"""),
 ("control","""import numpy as np,control as c
t=np.linspace(0,5,101);r=c.step_response(c.tf([1],[1,1]),T=t)
e=float(np.max(np.abs(np.asarray(r.outputs)-(1-np.exp(-t)))))
assert e<1e-10
metrics={'points':len(t),'max_error':e,'final_value':float(np.asarray(r.outputs)[-1])}
"""),
 ("gmpy2","""import gmpy2 as g
with g.local_context(g.context(),precision=256):
    x=g.sqrt(g.mpfr(2));e=abs(x*x-2)
    assert e<g.mpfr(2)**(-250)
    assert g.mpz(2)**200==2**200
    metrics={'precision_bits':256,'sqrt2_residual':str(e),'integer_bits':int((g.mpz(2)**200).bit_length())}
"""),
 ("python-flint","""from flint import fmpz_mat,fmpq,arb,ctx
A=fmpz_mat([[2,1],[1,2]]);assert A.det()==3
assert fmpq(1,3)+fmpq(1,6)==fmpq(1,2)
ctx.prec=200
x=arb(2).sqrt();assert (x*x).contains(arb(2))
metrics={'determinant':int(A.det()),'rational_sum':str(fmpq(1,3)+fmpq(1,6)),'precision_bits':ctx.prec}
"""),
 ("netcdf","""import numpy as np,netCDF4 as nc
p='/tmp/data.nc'
with nc.Dataset(p,'w',format='NETCDF4') as f:
    f.createDimension('x',3);f.createDimension('y',4)
    a=f.createVariable('a','i4',('x','y'),zlib=True);a[:]=np.arange(12).reshape(3,4)
with nc.Dataset(p,'r') as f:
    a=f.variables['a'];assert a.shape==(3,4) and np.array_equal(a[:],np.arange(12).reshape(3,4))
    assert a.filters()['zlib']
    metrics={'shape':list(a.shape),'sum':int(a[:].sum()),'compressed':True}
"""),
 ("rasterio","""import numpy as np,rasterio as r
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
a=np.arange(16,dtype=np.int16).reshape(4,4)
with MemoryFile() as f:
    with f.open(driver='GTiff',height=4,width=4,count=1,dtype='int16',crs='EPSG:4326',transform=from_origin(10,20,.5,.5)) as w:w.write(a,1)
    with f.open() as z:
        assert z.crs.to_epsg()==4326 and np.array_equal(z.read(1),a)
        assert z.xy(0,0)==(10.25,19.75)
        metrics={'sum':int(z.read(1).sum()),'epsg':z.crs.to_epsg(),'first_pixel_center':list(z.xy(0,0))}
"""),
 ("statsmodels","""import numpy as np,statsmodels.api as sm
x=np.arange(6,dtype=float);y=1+2*x
fit=sm.OLS(y,sm.add_constant(x)).fit()
assert np.allclose(fit.params,[1,2],atol=1e-12)
metrics={'coefficients':fit.params.tolist(),'rsquared':float(fit.rsquared)}
"""),
 ("salib","""import numpy as np
from SALib.sample import sobol as sample
from SALib.analyze import sobol as analyze
p={'num_vars':2,'names':['x','y'],'bounds':[[0,1],[0,1]]}
X=sample.sample(p,512,calc_second_order=False,seed=8)
Y=X[:,0]+2*X[:,1]
s=analyze.analyze(p,Y,calc_second_order=False,parallel=False,print_to_console=False,seed=8)
assert np.allclose(s['S1'],[.2,.8],atol=.04) and np.allclose(s['ST'],[.2,.8],atol=.04)
metrics={'evaluations':len(Y),'S1':s['S1'].tolist(),'ST':s['ST'].tolist()}
"""),
 ("dask","""import numpy as np,dask.array as da
a=da.arange(100000,chunks=8192,dtype=np.int64)
v=int(a.sum().compute(scheduler='synchronous'))
assert v==4999950000
metrics={'records':int(a.size),'chunks':a.npartitions,'sum':v}
"""),
]
EMIT="\nimport json\nlx_emit('metrics',json.dumps(metrics,sort_keys=True,separators=(',',':'),allow_nan=False).encode())\nprint('ok')\n"

def verify_metric(name,m):
    if name=="poisson-fem":
        assert m["dofs"]==[81,289,1089]
        assert len(m["l2_errors"])==3 and 0<m["l2_errors"][-1]<.002
        assert min(m["refinement_ratios"])>3.3 and max(m["relative_residuals"])<1e-9
    elif name=="meshio":assert m=={"points":3,"triangles":1,"field_sum":6.0}
    elif name=="pyamg":assert m["unknowns"]==4096 and m["relative_residual"]<1e-9 and m["max_solution_error"]<1e-7
    elif name=="control":assert m["points"]==101 and m["max_error"]<1e-10
    elif name=="gmpy2":assert m["precision_bits"]==256 and m["integer_bits"]==201 and float(m["sqrt2_residual"])<2**-250
    elif name=="python-flint":assert m=={"determinant":3,"rational_sum":"1/2","precision_bits":200}
    elif name=="netcdf":assert m=={"shape":[3,4],"sum":66,"compressed":True}
    elif name=="rasterio":assert m=={"sum":120,"epsg":4326,"first_pixel_center":[10.25,19.75]}
    elif name=="statsmodels":assert max(abs(a-b) for a,b in zip(m["coefficients"],[1,2]))<1e-12 and abs(m["rsquared"]-1)<1e-12
    elif name=="salib":assert m["evaluations"]==2048 and all(abs(v-t)<.04 for k in ("S1","ST") for v,t in zip(m[k],[.2,.8]))
    elif name=="dask":assert m["records"]==100000 and m["sum"]==4999950000

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--home",type=Path,required=True);p.add_argument("--state-dir",type=Path,required=True);a=p.parse_args()
    root=a.state_dir.resolve();root.mkdir(mode=0o700);db=root/"jobs.db";j=EngineeringLedger(a.home,db,create=True)
    def log(x):print(json.dumps(x,sort_keys=True,ensure_ascii=False),flush=True)
    log({"kind":"environment","runtime_build":j.build,"origin":j.origin,"capabilities":j.details,
         "logical_cpus":__import__('os').cpu_count(),"scope":"reviewed_local_synthetic_science"})
    failures=0
    try:
        for name,code in CASES:
            source=root/(name+".py");source.write_text(code+EMIT)
            req={"execution_profile":PROFILE,"origin":j.origin,"runtime_build":j.build,"request_id":name,
                 "source":source.name,"source_sha256":digest(source.read_bytes()),"inputs":[],
                 "outputs":[{"name":"metrics","max_bytes":4096}]}
            result=j.run(req,root);m=None
            passed=result["state"]=="succeeded" and result["stop_observed"] is True
            if passed:
                dest=root/(name+".json");j.export(result["job_id"],"metrics",dest)
                m=json.loads(dest.read_text());verify_metric(name,m)
                assert digest(dest.read_bytes())==result["result"]["binary_outputs"][0]["sha256"]
            assert j.run(req,root)==result
            log({"kind":"case","name":name,"pass":passed,"metrics":m,"result":result})
            failures+=not passed
            if result["state"]=="running":break
        if not failures:
            # Common portable input/output request: coefficients are reviewed
            # and hash-pinned. FEM, sparse solver and mesh serialization in one job.
            raw=b'{"refinement":3,"amplitude":2.0}';(root/"portable-input.json").write_bytes(raw)
            code="""from __future__ import annotations
import json,numpy as np,meshio
from skfem import MeshTri,Basis,ElementTriP1,asm,condense,LinearForm,Functional
from skfem.models.poisson import laplace
from scipy.sparse.linalg import spsolve
with open('/work/input-config.bin') as f: c=json.load(f)
assert c=={'refinement':3,'amplitude':2.0}
mesh=MeshTri().refined(c['refinement'])
basis=Basis(mesh,ElementTriP1(),intorder=5)
@LinearForm
def load(v,w): return c['amplitude']*2*np.pi**2*np.sin(np.pi*w.x[0])*np.sin(np.pi*w.x[1])*v
@Functional
def err(w): return (w.uh-c['amplitude']*np.sin(np.pi*w.x[0])*np.sin(np.pi*w.x[1]))**2
A,f,x,I=condense(asm(laplace,basis),asm(load,basis),D=basis.get_dofs())
x[I]=spsolve(A,f)
e=float(np.sqrt(err.assemble(basis,uh=basis.interpolate(x))))
assert e<.05
path='/tmp/field.vtu'
meshio.write(path,meshio.Mesh(np.column_stack((mesh.p.T,np.zeros(mesh.p.shape[1]))),[('triangle',mesh.t.T)],point_data={'u':x}))
z=meshio.read(path);assert np.allclose(z.point_data['u'],x)
with open(path,'rb') as f: lx_emit('mesh',f.read())
lx_emit('metrics',json.dumps({'dofs':int(basis.N),'l2_error':e,'triangles':int(mesh.t.shape[1])},sort_keys=True,separators=(',',':')).encode())
"""
            target={"id":"engineering","profile":PROFILE,"variant":VARIANT,"scope":SCOPE,
                    "origin":j.origin,"runtime_build":j.build}
            req={"schema":"lx.portable_job/v1","request_id":"portable-fem","code":code,
                "requirements":[{"operation":"skfem.poisson"},{"operation":"scipy.sparse.linalg.spsolve"},{"operation":"meshio.vtu"}],
                "inputs":[{"name":"config","bytes":len(raw),"sha256":digest(raw)}],
                "outputs":[{"name":"metrics","max_bytes":4096},{"name":"mesh","max_bytes":262144}],
                "minimum_guest_memory_bytes":0,"scratch_bytes":0,"allowed_targets":[target["id"]]}
            bindings=[{"name":"config","path":"portable-input.json"}]
            for name,obj in (("portable-request.json",req),("portable-target.json",target),("portable-bindings.json",bindings)):
                (root/name).write_text(json.dumps(obj,indent=2)+"\n")
            approval,_=prepare_plan(req,target)
            assert approval["state"]=="requires_operator_review"
            out=run(j,req,target,bindings,root,approval["review_sha256"]);r=out["result"]
            passed=r["state"]=="succeeded" and r["stop_observed"] is True
            m=None
            if passed:
                j.export(r["job_id"],"metrics",root/"portable-metrics.json")
                j.export(r["job_id"],"mesh",root/"portable-field.vtu")
                m=json.loads((root/"portable-metrics.json").read_text())
                assert m["dofs"]==81 and m["triangles"]==128 and m["l2_error"]<.05
                assert digest((root/"portable-field.vtu").read_bytes())==r["result"]["binary_outputs"][1]["sha256"]
            assert run(j,req,target,bindings,root,approval["review_sha256"])==out
            log({"kind":"case","name":"portable-fem","pass":passed,"metrics":m,"review":approval,"result":r})
            failures+=not passed
        count=j.db.execute("SELECT count(*) FROM jobs").fetchone()[0]
    finally:j.close()
    reader=Ledger(None,db,read_only=True)
    try:
        assert reader.db.execute("SELECT count(*) FROM jobs").fetchone()[0]==count
        first=reader.db.execute("SELECT job_id FROM jobs WHERE request_id='poisson-fem'").fetchone()
        if first is not None and reader.result(first[0])["state"]=="succeeded":
            reader.export(first[0],"metrics",root/"independent-fem.json")
            assert (root/"independent-fem.json").read_bytes()==(root/"poisson-fem.json").read_bytes()
    finally:reader.close()
    log({"kind":"summary","cases":len(CASES)+1,"recorded_jobs":count,"failures":failures,"repeat_extra_jobs":0,"hosted_calls":0})
    return 0 if failures==0 and count==len(CASES)+1 else 1
if __name__=="__main__":raise SystemExit(main())
