"""Read-only registry, evidence-based advice and exact result reuse for LX.

No runner launch, network, migration, automatic fallback or shared-slot claim.
Local database files are operator-trusted evidence, not remote authentication.
"""
import argparse
import json
from contextlib import contextmanager
from pathlib import Path
import os
import re
import sqlite3
import stat
import shutil

import native_jobs as nj
from native_engine import build_id
from native_cli import export_output
from workflow_plan import canonical, sha, binary_metadata, HASH, IDENT
from portable_plan import load_json, exact
import linux_cpu as lc

NATIVE=nj.PROFILE
CPU=lc.PROFILE
SCHEMA="lx.local_registry/v1"
QUERY="lx.local_requirements/v1"
ROOT=Path(__file__).resolve().parents[1]/"recovery"
NATIVE_BUILD="aa2316dfebd07df18f8ce7357df8ef8a8899fd2140545b04d7b65da00a0d7bef"
BUILDS={
 "base":("288271775a95193fd399ac203d6635f90a989f6846cf09bf3c9844e1b38e8af0","verification.jsonl",{
   "numpy-scipy-pandas":["scipy.linalg.solve","pandas.groupby"],"cvxpy-osqp":["cvxpy.OSQP"],
   "highs":["highspy.lp","scipy.optimize.linprog"],"wavelets":["pywt.waverec"],"hdf5":["h5py.gzip"],
   "jax":["jax.jit.grad"],"torch":["torch.autograd"],"arrow-polars-duckdb":["pyarrow.parquet","polars.groupby","duckdb.sql"],
   "scikit-image":["skimage.regionprops"],"sklearn":["sklearn.KMeans"],"sympy":["sympy.integrate"],
   "optuna":["optuna.GridSampler"],"xgboost":["xgboost.train"],"lightgbm":["lightgbm.train"]}),
 "science-plus":("6bc000a9a111ee267518ebb90f2ecaa1da19998fd6f7313ed8a271e6d8e7bc5e","verification-science-plus.jsonl",{
   "pymc-arviz":["pymc.Metropolis","arviz.hdi"],"numpyro":["numpyro.SVI"],"qutip":["qutip.sesolve"],
   "ase":["ase.EMT"],"pyscf":["pyscf.scf.RHF"],"shapely-pyproj":["shapely.intersection","pyproj.Transformer"],
   "zarr":["zarr.array"],"base-regression":["torch.tensor.sum","jax.grad","cvxpy.OSQP","duckdb.sql"],
   "portable-materials":["ase.Atoms","pyscf.scf.RHF"]}),
 "engineering-v1":("9a47052e3a499727df7d357fa0640141783bef7ecd82a08d653f46aacecb7e55","verification-engineering.jsonl",{
   "poisson-fem":["skfem.poisson"],"meshio":["meshio.vtu"],"pyamg":["pyamg.poisson"],
   "control":["control.step_response"],"gmpy2":["gmpy2.mpfr"],"python-flint":["flint.exact"],
   "netcdf":["netCDF4.compressed"],"rasterio":["rasterio.geotiff"],"statsmodels":["statsmodels.OLS"],
   "salib":["SALib.sobol"],"dask":["dask.array.sum"],"portable-fem":["skfem.poisson","scipy.sparse.linalg.spsolve","meshio.vtu"]}),
 "analysis-v1":("cfbe46f3e70adeb3ec887d3cc9799aaf62e08e2d34b1eeaeaef00542e3c9bd06","verification-analysis.jsonl",{
   "shap-tree":["shap.TreeExplainer"],"hdbscan":["hdbscan.HDBSCAN"],"umap-hdbscan":["umap.UMAP","hdbscan.HDBSCAN"]}),
}
# No inference from imports, installed package names or successful unrelated probes.

def valid(rx,x):return isinstance(x,str) and rx.fullmatch(x) is not None
def integer(x,a,b):return type(x) is int and a<=x<=b
def hash_bytes(b):return lc.digest(b)

def registry(x,base):
    exact(x,{"schema","targets"},"registry")
    if x["schema"]!=SCHEMA or not isinstance(x["targets"],list) or not 1<=len(x["targets"])<=16:
        raise ValueError("invalid registry")
    seen=set();origins=set();paths=set();out={}
    for t in x["targets"]:
        exact(t,{"id","profile","variant","origin","runtime_build","db"},"target")
        if not valid(IDENT,t["id"]) or t["id"] in seen or not valid(HASH,t["runtime_build"]) or not isinstance(t["db"],str) or not t["db"]:
            raise ValueError("invalid or duplicate target")
        if t["profile"]==NATIVE:
            if t["variant"]!="wasi" or not valid(re.compile(r"local:[0-9a-f]{32}"),t["origin"]):raise ValueError("invalid native target")
        elif t["profile"]==CPU:
            if t["variant"] not in BUILDS or not valid(re.compile(r"local-linux:[0-9a-f]{32}"),t["origin"]):raise ValueError("invalid CPU target")
        else:raise ValueError("only local retained job databases are supported")
        path=(Path(base)/t["db"]).absolute()
        if path.is_symlink():raise ValueError("registry database must not be symlink")
        resolved=path.resolve()
        if t["origin"] in origins or resolved in paths:raise ValueError("duplicate origin or database")
        seen.add(t["id"]);origins.add(t["origin"]);paths.add(resolved)
        out[t["id"]]={**t,"db":str(resolved)}
    return out

class NativeReader(nj.Jobs):
    """Use the existing read methods with a genuinely read-only connection."""
    def __init__(self,path):
        self.path=Path(path);self.engine=None;self.build=build_id()
        self.db=sqlite3.connect(self.path.as_uri()+"?mode=ro",uri=True,timeout=10)
        self.db.row_factory=sqlite3.Row
        try:
            self.db.execute("PRAGMA query_only=ON")
            r=self.db.execute("SELECT origin,build FROM identity WHERE id=1").fetchone()
            if r is None or not valid(HASH,r["build"]) or not valid(re.compile(r"local:[0-9a-f]{32}"),r["origin"]):
                raise ValueError("invalid native store identity")
            self.origin=r["origin"];self.pinned_build=r["build"];self.schema_version=self._schema_version()
        except BaseException:self.db.close();raise

@contextmanager
def open_target(t):
    path=Path(t["db"])
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode&0o077:
        raise ValueError("target database must be private regular file")
    j=NativeReader(path) if t["profile"]==NATIVE else lc.Ledger(None,path,read_only=True)
    try:
        actual=j.pinned_build if t["profile"]==NATIVE else j.build
        if (j.origin,actual)!=(t["origin"],t["runtime_build"]):raise ValueError("registry database identity mismatch")
        j.db.execute("BEGIN")  # one consistent read snapshot
        yield j
    finally:
        j.db.rollback();j.close()

def inventory_row(t,j):
    if t["profile"]==NATIVE:
        s=j.stats();states=s["jobs_by_state"]
        caps={"input_count":4,"input_bytes_each":262144,"output_count":4,"output_bytes_each":262144,
              "source_bytes":16384,"memory_metric":"guest_linear_memory","memory_bytes":512*1024**2,
              "scratch_bytes":8*1024**2,"guest_deadline_s":30,"fuel_metric":"wasmtime_instruction_fuel","fuel_max":30_000_000_000}
        store_max=s["store_bytes_max"];used=s["logical_blob_bytes"];retired=s["retired_receipts"];receipt_count=s["receipt_count"]
        job_max=s["jobs_max"];queue_max=s["queue_max"];receipt_max=s["receipt_history_max"]
    else:
        states={r[0]:r[1] for r in j.db.execute("SELECT state,count(*) FROM jobs GROUP BY state")}
        used=j.db.execute("SELECT coalesce(sum(length(data)),0) FROM blobs").fetchone()[0]
        caps={"input_count":4,"input_bytes_each":lc.MAX_FILE,"output_count":4,"output_bytes_each":lc.MAX_IO,
              "source_bytes":lc.SOURCE_MAX,"memory_metric":"per_process_address_space","memory_bytes":lc.MEMORY,
              "scratch_bytes":lc.TMP_BYTES,"wall_seconds":lc.WALL_SECONDS,"cpu_seconds_per_process":lc.CPU_SECONDS}
        store_max=None;retired=0;receipt_count=sum(states.values());job_max=lc.RETAINED_MAX;queue_max=None;receipt_max=None
    count=sum(states.values())
    return {"target":t["id"],"profile":t["profile"],"variant":t["variant"],"origin":t["origin"],
            "runtime_build":t["runtime_build"],"capabilities":caps,"jobs_by_state":states,
            "retained_jobs":count,"retained_jobs_max":job_max,"retired_receipts":retired,
            "receipt_count":receipt_count,"receipt_history_max":receipt_max,"queue_max":queue_max,
            "slot_held":states.get("running",0)>0,"logical_blob_bytes":used,"store_bytes_max":store_max,
            "sqlite_file_bytes":Path(t["db"]).stat().st_size,"filesystem_free_bytes":shutil.disk_usage(Path(t["db"]).parent).free,
            "scope":"read_only_snapshot_not_a_reservation","capabilities_scope":"reference_contract_not_live_measurement",
            "reference_build_known":t["runtime_build"]==(NATIVE_BUILD if t["profile"]==NATIVE else BUILDS[t["variant"]][0]),
            "runtime_revalidation_required":True}

def inventory(targets):
    out=[]
    for t in targets.values():
        with open_target(t) as j:out.append(inventory_row(t,j))
    return {"schema":"lx.local_inventory/v1","targets":out,"network_calls":0,"execution_started":False}

def operation_evidence(t):
    if t["profile"]==NATIVE:
        if t["runtime_build"]!=NATIVE_BUILD:return {}
        from portable_plan import BASE,base_evidence
        out={}
        for op,profiles in BASE.items():
            if NATIVE in profiles:
                evidence=base_evidence(op,NATIVE,NATIVE_BUILD)
                if evidence:out[op]=[evidence]
        return out
    build,filename,cases=BUILDS[t["variant"]]
    if t["runtime_build"]!=build:return {}
    path=ROOT/"linux-cpu"/filename
    rows=[json.loads(l) for l in path.read_text().splitlines()]
    env=rows[0]
    if env.get("runtime_build")!=build:raise ValueError("CPU evidence build mismatch")
    out={}
    for name,ops in cases.items():
        matches=[r for r in rows if r.get("kind")=="case" and r.get("name")==name]
        if len(matches)!=1:raise ValueError("missing or ambiguous case evidence")
        r=matches[0];result=r["result"];m=result.get("manifest",{})
        if (r.get("pass") is not True or result.get("state")!="succeeded" or result.get("stop_observed") is not True
            or result.get("runtime_build")!=build or m.get("runtime_build")!=build
            or sha(canonical(m))!=result.get("request_fingerprint")
            or sha(canonical(result["result"]))!=result.get("result_sha256")
            or result["result"].get("exit_code")!=0 or result["result"].get("stdout_truncated") is not False
            or result["result"].get("stderr_truncated") is not False):
            raise ValueError("invalid stopped operation evidence")
        for op in ops:out.setdefault(op,[]).append({"file":filename,"probe":name,"scope":"specific_local_behavior"})
    return out

def operations(targets):
    result=[]
    for t in targets.values():
        with open_target(t):evidence=operation_evidence(t)
        result.append({"target":t["id"],"profile":t["profile"],"variant":t["variant"],
                       "runtime_build":t["runtime_build"],"operations":evidence})
    return {"schema":"lx.local_operations/v1","targets":result,"execution_started":False,
            "note":"Fixed local probes only; no full API or current runtime attestation."}

def history(j,t,limit=50,before=None):
    if not integer(limit,1,100) or before is not None and not integer(before,1,2**63-1):raise ValueError("invalid history range")
    if t["profile"]==NATIVE:
        listing=j.list_jobs(limit,before)
        rows=listing["jobs"];cursor=listing["next_before"]
    else:
        bound=before if before is not None else 2**63-1
        found=j.db.execute("SELECT rowid AS seq,job_id FROM jobs WHERE rowid<? ORDER BY rowid DESC LIMIT ?",(bound,limit+1)).fetchall()
        rows=[]
        for x in found[:limit]:
            r=j.result(x["job_id"]);r["seq"]=x["seq"];rows.append(r)
        cursor=rows[-1]["seq"] if len(found)>limit else None
    return {"target":t["id"],"jobs":[{k:r[k] for k in ("seq","job_id","attempt_id","state","retention","stop_observed","result_available") if k in r} for r in rows],
            "next_before":cursor,"execution_started":False}

def recommend(q,targets):
    exact(q,{"schema","allowed_targets","operations","source_bytes","input_sizes","output_sizes","memory","scratch_bytes"},"requirements")
    if q["schema"]!=QUERY or not isinstance(q["allowed_targets"],list) or not q["allowed_targets"] or not all(isinstance(x,str) and x in targets for x in q["allowed_targets"]) or len(set(q["allowed_targets"]))!=len(q["allowed_targets"]):
        raise ValueError("invalid explicitly allowed targets")
    ops=q["operations"]
    if not isinstance(ops,list) or not 1<=len(ops)<=16 or not all(isinstance(x,str) and 1<=len(x)<=128 for x in ops) or len(set(ops))!=len(ops):
        raise ValueError("invalid operation requirements")
    for k in ("input_sizes","output_sizes"):
        if not isinstance(q[k],list) or len(q[k])>4 or not all(integer(x,1,16*1024**2) for x in q[k]):raise ValueError("invalid I/O sizes")
    if not integer(q["source_bytes"],1,16384) or not integer(q["scratch_bytes"],0,64*1024**2):
        raise ValueError("invalid size requirements")
    if q["memory"] is not None:
        exact(q["memory"],{"metric","minimum_bytes"},"memory")
        if q["memory"]["metric"] not in ("guest_linear_memory","per_process_address_space") or not integer(q["memory"]["minimum_bytes"],1,4*1024**3):
            raise ValueError("invalid memory metric")
    rows=[]
    for id_ in q["allowed_targets"]:
        t=targets[id_]
        with open_target(t) as j:s=inventory_row(t,j)
        c=s["capabilities"];reasons=[]
        evidence=operation_evidence(t)
        for op in ops:
            if op not in evidence:reasons.append("unverified_operation:"+op)
        if q["source_bytes"]>c["source_bytes"]:reasons.append("source_limit")
        if any(x>c["input_bytes_each"] for x in q["input_sizes"]):reasons.append("input_limit")
        if any(x>c["output_bytes_each"] for x in q["output_sizes"]):reasons.append("output_limit")
        if q["memory"] is not None:
            if q["memory"]["metric"]!=c["memory_metric"]:reasons.append("incomparable_memory_metric")
            elif q["memory"]["minimum_bytes"]>c["memory_bytes"]:reasons.append("memory_limit")
        if q["scratch_bytes"]>c["scratch_bytes"]:reasons.append("scratch_limit")
        if s["slot_held"]:reasons.append("slot_held")
        if s["retained_jobs"]>=s["retained_jobs_max"]:reasons.append("job_history_full")
        if s["receipt_history_max"] is not None and s["receipt_count"]>=s["receipt_history_max"]:reasons.append("receipt_history_full")
        if s["queue_max"] is not None and s["jobs_by_state"].get("queued",0):reasons.append("queued_work_present")
        # Conservative advisory headroom. Inputs could already be registered;
        # never count a capacity snapshot as a reservation or RSS budget.
        declared=sum(q["input_sizes"])+sum(q["output_sizes"])
        if s["store_bytes_max"] is not None and s["logical_blob_bytes"]+declared>s["store_bytes_max"]:reasons.append("conservative_store_headroom")
        if s["filesystem_free_bytes"]<declared:reasons.append("filesystem_headroom")
        rows.append({"target":id_,"profile":t["profile"],"variant":t["variant"],
                     "status":"held" if reasons else "requires_operator_review" if t["profile"]==CPU else "candidate_local_evidence",
                     "reasons":reasons,"evidence":{op:evidence[op] for op in ops if op in evidence},
                     "runtime_revalidation_required":True})
    return {"schema":"lx.local_advice/v1","candidates":rows,"selected_target":None,
            "execution_started":False,"network_calls":0,"automatic_fallback":False,
            "note":"Individual fixed operation probes and a point-in-time capacity check, not joint-workload qualification, admission, or scheduling."}

def verified_outputs(j,t,r):
    if r["state"]!="succeeded" or r.get("stop_observed") is not True or r.get("retention")=="purged":
        raise ValueError("result is not retained stopped success")
    out=r.get("result")
    if not isinstance(out,dict) or out.get("exit_code")!=0 or out.get("error") is not None or out.get("stdout_truncated") is not False or out.get("stderr_truncated") is not False:
        raise ValueError("incomplete result")
    m=r["execution_manifest"] if t["profile"]==NATIVE else r["manifest"]
    decl=m.get("outputs",[])
    actual=out.get("binary_outputs",[])
    if not isinstance(decl,list) or not isinstance(actual,list) or len(decl)!=len(actual):
        raise ValueError("output declaration mismatch")
    if len(decl)>4:raise ValueError("output count")
    names=set();checked=[]
    for spec,item in zip(decl,actual):
        name=spec["name"]
        if not valid(lc.NAME,name) or name in names or item.get("name")!=name:
            raise ValueError("output name mismatch")
        names.add(name)
        if t["profile"]==NATIVE:meta=binary_metadata(r,name);raw=j._blob(meta["sha256"])
        else:
            meta=item;row=j.db.execute("SELECT data FROM blobs WHERE sha=?",(meta.get("sha256"),)).fetchone()
            if row is None:raise ValueError("missing output")
            raw=bytes(row[0])
        if not valid(HASH,meta.get("sha256")) or not integer(meta.get("bytes"),1,spec["max_bytes"]) or len(raw)!=meta["bytes"] or hash_bytes(raw)!=meta["sha256"]:
            raise ValueError("output integrity")
        checked.append({"name":name,"sha256":meta["sha256"],"bytes":len(raw)})
    if "artifact" in m:
        if t["profile"]!=NATIVE or checked:raise ValueError("unexpected legacy artifact")
        meta=binary_metadata(r);raw=j._blob(meta["sha256"])
        if len(raw)!=meta["bytes"] or hash_bytes(raw)!=meta["sha256"]:raise ValueError("artifact integrity")
        checked.append({"name":None,"sha256":meta["sha256"],"bytes":len(raw)})
    return {"outputs":checked,"stdout":out.get("stdout",""),"stderr":out.get("stderr","")}

def reuse_key(t,manifest,payload=None):
    # Retain every execution field, only omit the request identity. Native
    # keys also include the exact original payload (minus request ID).
    m=dict(manifest)
    if t["profile"]==NATIVE:
        m.pop("request_fingerprint")
        p=dict(payload);p.pop("request_id")
        semantic={"manifest":m,"payload":p}
    else:
        m.pop("request_id");semantic={"manifest":m}
    return sha(canonical({"schema":"lx.local_reuse_key/v1","profile":t["profile"],"variant":t["variant"],**semantic}))

def stored_key(j,t,row):
    r=j.result(row["job_id"])
    if t["profile"]==NATIVE:
        raw=row["payload"]
        if not isinstance(raw,str) or sha(raw)!=row["fingerprint"]:raise ValueError("payload integrity")
        a=json.loads(raw);m=r["execution_manifest"]
        if (a.get("request_id")!=row["request_id"] or a.get("origin")!=t["origin"] or a.get("runtime_build")!=t["runtime_build"]
            or a.get("execution_profile")!=NATIVE or sha(a["code"])!=m.get("source_sha256")):
            raise ValueError("native payload identity mismatch")
        return reuse_key(t,m,a),r,a
    return reuse_key(t,r["manifest"]),r,None

def request_key(j,t,req,base):
    """Calculate a reuse key from exact backend request, without submitting it."""
    if not isinstance(req,dict):raise ValueError("invalid request")
    if t["profile"]==CPU:
        if (req.get("execution_profile"),req.get("origin"),req.get("runtime_build"))!=(CPU,t["origin"],t["runtime_build"]):
            raise ValueError("request target mismatch")
        _,_,specs,files=lc.validate(req,Path(base))
        m={"schema":"lx.linux_cpu_job/v1","profile":CPU,"origin":t["origin"],"runtime_build":t["runtime_build"],
           "request_id":req["request_id"],"source_sha256":req["source_sha256"],"inputs":files,"outputs":specs}
        return reuse_key(t,m)
    # Recreate the native manifest using the same validated bytes and resource
    # metadata as native admission, with zero writes and no engine import.
    specs,fuel=j._validate(req);j._inputs(req);bundles=j._resources(req)
    m=j._manifest(req,sha(canonical(req)),specs,fuel,bundles)
    return reuse_key(t,m,req)

def lookup(j,t,key):
    if not valid(HASH,key):raise ValueError("invalid reuse key")
    found=[]
    for row in j.db.execute("SELECT * FROM jobs WHERE state='succeeded' ORDER BY job_id"):
        k,r,p=stored_key(j,t,row)
        if k!=key:continue
        if t["profile"]==NATIVE:
            # Exact native request reconstruction also checks the retained
            # input bytes and dependencies against their manifest.
            if request_key(j,t,p,Path("."))!=key:raise ValueError("native manifest reconstruction mismatch")
        value=verified_outputs(j,t,r)
        found.append((r,value))
    base={"schema":"lx.local_reuse/v1","target":t["id"],"key":key,"execution_started":False,"automatic_replay":False}
    if not found:return {**base,"state":"miss"}
    if len({canonical(v) for _,v in found})!=1:
        return {**base,"state":"conflicting_results","matching_jobs":len(found)}
    r,v=found[0]
    return {**base,"state":"hit","matching_jobs":len(found),"job_id":r["job_id"],"attempt_id":r["attempt_id"],
            "origin":t["origin"],"runtime_build":t["runtime_build"],"result_sha256":r["result_sha256"],
            "verified_outputs":v["outputs"],"note":"Original retained result only; no new job or request receipt."}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("registry",type=Path)
    sub=p.add_subparsers(dest="command",required=True);sub.add_parser("inventory");sub.add_parser("operations")
    a=sub.add_parser("recommend");a.add_argument("requirements",type=Path)
    for command in ("history","result","export","key","reuse"):
        a=sub.add_parser(command);a.add_argument("target")
        if command=="history":
            a.add_argument("--limit",type=int,default=50);a.add_argument("--before",type=int)
        if command in ("result","export"):a.add_argument("job_id")
        if command=="export":
            a.add_argument("name");a.add_argument("destination",type=Path)
        if command=="key":a.add_argument("request",type=Path)
        if command=="reuse":
            a.add_argument("request",type=Path);a.add_argument("--reviewed-deterministic-reuse",action="store_true",required=True)
    a=p.parse_args();targets=registry(load_json(a.registry),a.registry.resolve().parent)
    if a.command=="inventory":out=inventory(targets)
    elif a.command=="recommend":out=recommend(load_json(a.requirements),targets)
    elif a.command=="operations":out=operations(targets)
    else:
        if a.target not in targets:p.error("unknown target")
        t=targets[a.target]
        with open_target(t) as j:
            if a.command=="history":out=history(j,t,a.limit,a.before)
            elif a.command=="result":out=j.result(a.job_id)
            elif a.command=="export":
                out=export_output(j,a.job_id,a.destination,None if a.name=="-" else a.name) if t["profile"]==NATIVE else j.export(a.job_id,a.name,a.destination)
            elif a.command=="key":
                out={"target":a.target,"key":request_key(j,t,load_json(a.request),a.request.resolve().parent),"execution_started":False}
            else:out=lookup(j,t,request_key(j,t,load_json(a.request),a.request.resolve().parent))
    print(json.dumps(out,indent=2,sort_keys=True,ensure_ascii=False))
    return 3 if out.get("state") in ("miss","conflicting_results") else 0
if __name__=="__main__":raise SystemExit(main())
