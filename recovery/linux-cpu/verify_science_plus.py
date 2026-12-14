"""Fixed, synthetic acceptance of the science-plus Linux CPU variant."""
import argparse
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"dispatch"))
from linux_cpu_science import ScienceLedger
from linux_cpu import Ledger,PROFILE,digest
from linux_cpu_portable import prepare_plan,run,SCOPE

CASES=[
 ("pymc-arviz","import os\nos.environ['PYTENSOR_FLAGS']='cxx=,mode=FAST_COMPILE'\nimport numpy as np,pymc as pm,arviz as az\nwith pm.Model() as m:\n x=pm.Normal('x',mu=0,sigma=1)\n pm.Normal('y',mu=x,sigma=1,observed=np.array([.2,.4]))\n f=m.compile_logp();assert abs(float(f({'x':0.0}))+1.5*np.log(2*np.pi)+.1)<1e-8\n r=pm.sample(20,tune=20,chains=1,cores=1,random_seed=12,step=pm.Metropolis(),progressbar=False,compute_convergence_checks=False)\nassert r.posterior.x.shape==(1,20) and np.isfinite(r.posterior.x.values).all()\nhdi=az.hdi(np.arange(10,dtype=float),hdi_prob=.8);assert hdi.shape==(2,) and hdi[1]>hdi[0]"),
 ("numpyro","import numpy as np,jax,jax.numpy as jnp,numpyro,numpyro.distributions as d\nfrom numpyro.infer import SVI,Trace_ELBO,autoguide\nfrom numpyro.optim import Adam\ndef model():\n x=numpyro.sample('x',d.Normal(0.,1.))\n numpyro.sample('y',d.Normal(x,1.),obs=jnp.array(.5))\ns=SVI(model,autoguide.AutoNormal(model),Adam(.05),Trace_ELBO());state=s.init(jax.random.PRNGKey(3))\nfor i in range(10): state,loss=s.update(state)\nassert np.isfinite(float(loss)) and jax.default_backend()=='cpu'"),
 ("qutip","import numpy as np,qutip as q\nh=.5*q.sigmax();r=q.sesolve(h,q.basis(2,0),[0.,np.pi],e_ops=[q.sigmaz()]);assert np.allclose(r.expect[0],[1.,-1.],atol=1e-5)"),
 ("ase","import numpy as np\nfrom ase.build import bulk\nfrom ase.calculators.emt import EMT\na=bulk('Cu','fcc',a=3.6,cubic=True);a.calc=EMT();e=a.get_potential_energy();f=a.get_forces();assert len(a)==4 and np.isfinite(e) and f.shape==(4,3) and np.max(np.abs(f))<1e-6"),
 ("pyscf","import numpy as np\nfrom pyscf import gto,scf,lib\nlib.num_threads(1)\nm=gto.M(atom='H 0 0 0; H 0 0 0.74',basis='sto-3g',unit='Angstrom',verbose=0)\nf=scf.RHF(m);f.chkfile=None;e=f.kernel();assert f.converged and abs(e-(-1.1167593074))<1e-6"),
 ("shapely-pyproj","from shapely.geometry import box\nfrom pyproj import Transformer\nassert abs(box(0,0,2,2).intersection(box(1,1,3,3)).area-1)<1e-12\ntr=Transformer.from_crs(4326,3857,always_xy=True);x,y=tr.transform(1,0);assert abs(x-111319.49079327357)<1e-5 and abs(y)<1e-8"),
 ("zarr","import numpy as np,zarr\nx=np.arange(12,dtype=np.int32).reshape(3,4)\na=zarr.create_array(store='/tmp/array.zarr',shape=x.shape,chunks=(2,2),dtype=x.dtype,overwrite=False);a[:]=x\nb=zarr.open_array('/tmp/array.zarr',mode='r');assert np.array_equal(b[:],x) and b.chunks==(2,2)"),
 ("base-regression","import numpy as np,torch,jax,jax.numpy as jnp\nimport cvxpy as cp,pyarrow as pa,duckdb\nassert torch.version.cuda is None and torch.tensor([1,2]).sum().item()==3\nassert float(jax.grad(lambda x:x*x)(3.))==6.\nx=cp.Variable();p=cp.Problem(cp.Minimize(cp.square(x-2)));p.solve(solver='OSQP');assert abs(x.value-2)<1e-5\nc=duckdb.connect();c.execute('SET threads=1');c.register('t',pa.table({'v':[1,2]}));assert c.execute('select sum(v) from t').fetchone()==(3,);c.close()"),
]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--home",type=Path,required=True);p.add_argument("--state-dir",type=Path,required=True);a=p.parse_args()
    root=a.state_dir.resolve();root.mkdir(mode=0o700);db=root/"jobs.db";j=ScienceLedger(a.home,db,create=True)
    def log(x):print(json.dumps(x,sort_keys=True,ensure_ascii=False),flush=True)
    log({"kind":"environment","runtime_build":j.build,"origin":j.origin,"capabilities":j.details,
         "logical_cpus":__import__('os').cpu_count()})
    failures=0
    try:
        for name,code in CASES:
            source=root/(name+".py");source.write_text(code+"\nlx_emit('answer',b'passed')\nprint('ok')\n")
            req={"execution_profile":PROFILE,"origin":j.origin,"runtime_build":j.build,"request_id":name,
                 "source":source.name,"source_sha256":digest(source.read_bytes()),"inputs":[],
                 "outputs":[{"name":"answer","max_bytes":16}]}
            result=j.run(req,root)
            passed=result["state"]=="succeeded" and result["stop_observed"] is True
            if passed:
                dest=root/(name+".answer");j.export(result["job_id"],"answer",dest)
                passed=dest.read_bytes()==b"passed"
            repeated=j.run(req,root)
            assert repeated["job_id"]==result["job_id"] and repeated["attempt_id"]==result["attempt_id"]
            log({"kind":"case","name":name,"pass":passed,"result":result})
            failures+=not passed
            if result["state"]=="running":break
        if not failures:
            raw=b'{"bond_angstrom":0.74}';(root/"portable-input.json").write_bytes(raw)
            code="""from __future__ import annotations
import json,numpy as np
from ase import Atoms
from pyscf import gto,scf,lib
with open('/work/input-geometry.bin') as f: length=json.load(f)['bond_angstrom']
a=Atoms('H2',positions=[[0,0,0],[0,0,length]])
lib.num_threads(1)
m=gto.M(atom=list(zip(a.get_chemical_symbols(),a.positions.tolist())),basis='sto-3g',unit='Angstrom',verbose=0)
f=scf.RHF(m);f.chkfile=None;e=f.kernel();assert f.converged and abs(e+1.1167593074)<1e-6
lx_emit('answer',json.dumps({'energy_hartree':round(float(e),8),'atoms':len(a)},sort_keys=True,separators=(',',':')).encode())
"""
            target={"id":"science-plus","profile":PROFILE,"variant":"science-plus","scope":SCOPE,"origin":j.origin,"runtime_build":j.build}
            req={"schema":"lx.portable_job/v1","request_id":"portable-materials","code":code,
                 "requirements":[{"operation":"ase.Atoms"},{"operation":"pyscf.scf.RHF"}],
                 "inputs":[{"name":"geometry","bytes":len(raw),"sha256":digest(raw)}],
                 "outputs":[{"name":"answer","max_bytes":128}],"minimum_guest_memory_bytes":0,"scratch_bytes":0,"allowed_targets":[target["id"]]}
            bindings=[{"name":"geometry","path":"portable-input.json"}]
            for name,obj in (("portable-request.json",req),("portable-target.json",target),("portable-bindings.json",bindings)):
                (root/name).write_text(json.dumps(obj,indent=2)+"\n")
            approval,_=prepare_plan(req,target)
            assert approval["state"]=="requires_operator_review"
            out=run(j,req,target,bindings,root,approval["review_sha256"])
            result=out["result"];passed=result["state"]=="succeeded" and result["stop_observed"] is True
            if passed:
                j.export(result["job_id"],"answer",root/"portable-answer.json")
                passed=json.loads((root/"portable-answer.json").read_text())=={"energy_hartree":-1.11675931,"atoms":2}
            assert run(j,req,target,bindings,root,approval["review_sha256"])==out
            log({"kind":"case","name":"portable-materials","pass":passed,"review":approval,"result":result})
            failures+=not passed
        count=j.db.execute("SELECT count(*) FROM jobs").fetchone()[0]
    finally:j.close()
    j=Ledger(None,db,read_only=True)
    try:assert j.db.execute("SELECT count(*) FROM jobs").fetchone()[0]==count
    finally:j.close()
    log({"kind":"summary","cases":len(CASES)+1,"recorded_jobs":count,"failures":failures,
         "repeat_extra_jobs":0,"hosted_calls":0})
    return 0 if failures==0 and count==len(CASES)+1 else 1
if __name__=="__main__":raise SystemExit(main())
