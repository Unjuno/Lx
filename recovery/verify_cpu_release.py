"""Final CPU-only local acceptance on four installed real runtimes.

Creates new synthetic test stores. The named original fixture stores are
read-only audited, never used for new computations. No hosted calls.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import os
import platform

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"dispatch"))
import lx_cpu_release as release
import lx_local as local
from native_jobs import Jobs
from native_engine import PROFILE as WASI
from linux_cpu import Ledger, PROFILE as CPU, digest
from linux_cpu_science import ScienceLedger
from linux_cpu_engineering import EngineeringLedger
from linux_cpu_analysis import AnalysisLedger

DATA=b'{"x":[1,2,3]}'
def sha_file(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def log(x):print(json.dumps(x,sort_keys=True,ensure_ascii=False),flush=True)

def spec(target,rid,code,operations,inputs=(),bindings=(),datasets=()):
    return {"schema":release.SCHEMA,"target":target,"request":{
        "schema":"lx.portable_job/v1","request_id":rid,"code":code,
        "requirements":[{"operation":op} for op in operations],"inputs":list(inputs),
        "outputs":[{"name":"answer","max_bytes":128}],
        "minimum_guest_memory_bytes":0,"scratch_bytes":0,"allowed_targets":[target]},
        "datasets":list(datasets),"bundles":[],"bindings":list(bindings),"qualification_refs":[]}

COMMON="""import json,numpy as np
with open('/work/input-data.bin') as f: x=np.array(json.load(f)['x'],dtype=np.int64)
assert x.tolist()==[1,2,3]
lx_emit('answer',json.dumps({'sum':int(x.sum())},separators=(',',':')).encode())
"""
JAX="""import json,jax,jax.numpy as jnp
assert jax.default_backend()=='cpu'
with open('/work/input-data.bin') as f: x=jnp.array(json.load(f)['x'],dtype=jnp.float32)
g=jax.jit(jax.grad(lambda y:jnp.sum(y*y)))(x)
assert g.tolist()==[2.,4.,6.]
lx_emit('answer',json.dumps({'gradient':[int(v) for v in g.tolist()]},separators=(',',':')).encode())
"""
PHYSICS="""import json,numpy as np
from ase import Atoms
from pyscf import gto,scf,lib
a=Atoms('H2',positions=[[0,0,0],[0,0,.74]])
lib.num_threads(1)
m=gto.M(atom=list(zip(a.get_chemical_symbols(),a.positions.tolist())),basis='sto-3g',unit='Angstrom',verbose=0)
f=scf.RHF(m);f.chkfile=None;e=f.kernel()
assert f.converged and abs(e+1.1167593074)<1e-6
lx_emit('answer',json.dumps({'energy_hartree':round(float(e),8)},separators=(',',':')).encode())
"""
FEM="""import json,numpy as np
from skfem import MeshTri,Basis,ElementTriP1,asm,condense,solve,LinearForm,Functional
from skfem.models.poisson import laplace
@LinearForm
def f(v,w): return 2*np.pi**2*np.sin(np.pi*w.x[0])*np.sin(np.pi*w.x[1])*v
@Functional
def error(w): return (w.uh-np.sin(np.pi*w.x[0])*np.sin(np.pi*w.x[1]))**2
b=Basis(MeshTri().refined(4),ElementTriP1(),intorder=5)
u=solve(*condense(asm(laplace,b),asm(f,b),D=b.get_dofs()))
e=float(np.sqrt(error.assemble(b,uh=b.interpolate(u))))
assert e<.006 and b.N==289
lx_emit('answer',json.dumps({'dofs':int(b.N),'l2_error':round(e,8)},separators=(',',':')).encode())
"""

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("base-home","science-home","engineering-home","old-registry","state-dir"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--analysis-home",type=Path)
    a=p.parse_args();root=a.state_dir.resolve();root.mkdir(mode=0o700)
    old=local.registry(local.load_json(a.old_registry),a.old_registry.resolve().parent)
    before={k:sha_file(t["db"]) for k,t in old.items()}
    (root/"data.json").write_bytes(DATA)
    targets=[];homes={}
    ndb=root/"wasi.db";n=Jobs(ndb,create=True)
    try:
        blob=n.put(DATA)
        targets.append({"id":"wasi","profile":WASI,"variant":"wasi","origin":n.origin,"runtime_build":n.pinned_build,"db":str(ndb)})
    finally:n.close()
    variants=[("base","base",Ledger,a.base_home),
        ("science","science-plus",ScienceLedger,a.science_home),
        ("engineering","engineering-v1",EngineeringLedger,a.engineering_home)]
    if a.analysis_home:variants.append(("analysis","analysis-v1",AnalysisLedger,a.analysis_home))
    for id_,variant,cls,home in variants:
        path=root/(id_+".db");homes[id_]=home.resolve()
        j=cls(home,path,create=True)
        try:targets.append({"id":id_,"profile":CPU,"variant":variant,"origin":j.origin,"runtime_build":j.build,"db":str(path)})
        finally:j.close()
    config={"schema":local.SCHEMA,"targets":targets}
    (root/"registry.json").write_text(json.dumps(config,indent=2)+"\n")
    ts=local.registry(config,root);cpath=root/"coordinator.db"
    log({"kind":"environment","scope":"reviewed_local_cpu_release_acceptance","gpu_required":False,
         "python":platform.python_version(),"host":platform.platform(),"logical_cpus":os.cpu_count(),
         "targets":[{k:v for k,v in t.items() if k!="db"} for t in targets]})
    wanted=[{"name":"data","bytes":len(DATA),"sha256":digest(DATA)}]
    datasets=[{"name":"data","dataset_id":blob["dataset_id"],"offset":0,"length":len(DATA),"sha256":digest(DATA)}]
    cases=[
        (spec("wasi","wasi-summary",COMMON,["numpy.ndarray"],wanted,datasets=datasets),{"sum":6}),
        (spec("base","cpu-gradient",JAX,["jax.jit.grad"],wanted,bindings=[{"name":"data","path":"data.json"}]),{"gradient":[2,4,6]}),
        (spec("science","cpu-molecule",PHYSICS,["ase.Atoms","pyscf.scf.RHF"]),{"energy_hartree":-1.11675931}),
        (spec("engineering","cpu-fem",FEM,["skfem.poisson"]),{"dofs":289,"l2_error":0.00537749}),
    ]
    if a.analysis_home:
        sys.path.insert(0,str(HERE/"linux-cpu"))
        from verify_analysis import CASES as analysis_cases
        probes=dict(analysis_cases)
        cases.extend([
            (spec("analysis","cpu-shap",probes["shap-tree"]+"\nlx_emit('answer',json.dumps({'top_feature':metrics['top_feature'],'shape':metrics['shape']},separators=(',',':')).encode())\n",["shap.TreeExplainer"]),{"top_feature":0,"shape":[16,3]}),
            (spec("analysis","cpu-umap-cluster",probes["umap-hdbscan"]+"\nlx_emit('answer',json.dumps({'embedding_shape':metrics['embedding_shape'],'clusters':metrics['clusters']},separators=(',',':')).encode())\n",["umap.UMAP","hdbscan.HDBSCAN"]),{"embedding_shape":[96,2],"clusters":3})])
    c=release.Coordinator(cpath,ts,create=True)
    try:
        for s,expect in cases:
            rid=s["request"]["request_id"];target=s["target"]
            (root/(rid+".json")).write_text(json.dumps(s,indent=2)+"\n")
            planned=release.compile_request(s,ts,root)
            assert c.status()["slot_held"] is None
            r=c.run(s,root,planned["approval_sha256"],homes.get(target))
            assert r["state"]=="succeeded",r
            out=root/(rid+".answer");c.export(rid,"answer",out)
            assert json.loads(out.read_text())==expect
            assert c.run(s,root,planned["approval_sha256"],homes.get(target))==r
            assert c.resume(rid)==r and c.status()["slot_held"] is None
            log({"kind":"case","name":rid,"profile":target,"pass":True,"result":r,
                 "output":json.loads(out.read_text()),"output_sha256":sha_file(out),"repeat_extra_jobs":0})
        # Simulate an interruption after the coordinator intent and backend
        # queued receipt were committed. Close and reopen both before resume.
        s=spec("wasi","wasi-resume",COMMON,["numpy.ndarray"],wanted,datasets=datasets)
        plan=release.compile_request(s,ts,root)
        assert c.reserve(plan)
        j=Jobs(ts["wasi"]["db"])
        try:
            q=j.submit(plan["action"]["arguments"]);assert q["state"]=="queued"
        finally:j.close()
        assert c.collect("wasi-resume")["reason"]=="queued"
        try:c.reserve(release.compile_request(spec("engineering","blocked-fem",FEM,["skfem.poisson"]),ts,root))
        except ValueError as e:assert "slot held" in str(e)
        else:raise AssertionError("global slot not held")
        log({"kind":"paused","request_id":"wasi-resume","backend_job_id":q["job_id"],"other_target_held":True})
    finally:c.close()
    c=release.Coordinator(cpath,ts)
    try:
        resumed=c.resume("wasi-resume");assert resumed["state"]=="succeeded" and resumed["result"]["job_id"]==q["job_id"]
        c.export("wasi-resume","answer",root/"resumed.answer");assert (root/"resumed.answer").read_bytes()==(root/"wasi-summary.answer").read_bytes()
        assert c.resume("wasi-resume")==resumed
        log({"kind":"case","name":"wasi-resume","profile":"wasi","pass":True,"result":resumed,"same_queued_job":True})
        fail=spec("engineering","expected-failure","raise ValueError('fixed acceptance failure')",["skfem.poisson"])
        plan=release.compile_request(fail,ts,root)
        r=c.run(fail,root,plan["approval_sha256"],homes["engineering"])
        assert r["state"]=="failed" and r["result"]["stop_observed"] is True
        assert c.run(fail,root,plan["approval_sha256"],homes["engineering"])==r
        assert c.status()["slot_held"] is None
        log({"kind":"case","name":"expected-failure","profile":"engineering","pass":True,"result":r})
        # A global ID cannot silently switch to another backend.
        conflicting=spec("engineering","cpu-gradient",FEM,["skfem.poisson"])
        try:c.reserve(release.compile_request(conflicting,ts,root))
        except ValueError as e:assert "idempotency conflict" in str(e)
        else:raise AssertionError("common ID routed again")
        status=c.status()
        assert {r["state"]:r["count"] for r in status["counts"]}=={"succeeded":len(cases)+1,"failed":1}
        counts={t["target"]:t["retained_jobs"] for t in status["inventory"]["targets"]}
        assert counts=={"wasi":2,"base":1,"science":1,"engineering":2,**({"analysis":2} if a.analysis_home else {})}
        log({"kind":"coordinator_status","status":status})
    finally:c.close()
    after={k:sha_file(t["db"]) for k,t in old.items()}
    assert before==after
    log({"kind":"summary","gpu_required":False,"profiles_executed":len(targets),"actual_jobs":len(cases)+2,"succeeded":len(cases)+1,
         "expected_failure":1,"all_expected_outcomes":True,"same_job_resume":True,"repeat_extra_jobs":0,
         "cross_target_duplicate_rejected":True,"global_slot_held_during_pending":True,
         "old_databases_unchanged":True,"old_database_sha256":after,"hosted_calls":0})

if __name__=="__main__":raise SystemExit(main())
