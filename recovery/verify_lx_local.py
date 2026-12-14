"""Read-only acceptance using the previously executed synthetic LX fixtures.

No scientific process is started, and all four original database files are
hashed before and after. Evidence links the original actual stopped jobs.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"dispatch"))
from lx_local import (NATIVE,CPU,SCHEMA,QUERY,registry,inventory,operations,
                      recommend,open_target,history,request_key,lookup)
from native_cli import export_output
from portable_plan import load_json

def sha_file(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def rows(file):
    return [json.loads(l) for l in Path(file).read_text().splitlines()]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("native-dir","base-dir","science-dir","engineering-dir","state-dir"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args();root=a.state_dir.resolve();root.mkdir(mode=0o700)
    lib=HERE/"library-compat";cpu=HERE/"linux-cpu"
    cases=[
        ("wasi",NATIVE,"wasi",a.native_dir.resolve(),"native.db",lib/"verification-portable.jsonl","common-native"),
        ("base",CPU,"base",a.base_dir.resolve(),"jobs.db",cpu/"verification.jsonl","jax"),
        ("science",CPU,"science-plus",a.science_dir.resolve(),"jobs.db",cpu/"verification-science-plus.jsonl","pyscf"),
        ("engineering",CPU,"engineering-v1",a.engineering_dir.resolve(),"jobs.db",cpu/"verification-engineering.jsonl","poisson-fem"),
    ]
    config={"schema":SCHEMA,"targets":[]};expected={};folders={}
    for id_,profile,variant,folder,db,file,name in cases:
        records=rows(file)
        r=next(x["result"] for x in records if x.get("name")==name and x.get("kind") in ("case","native_case"))
        m=r["execution_manifest"] if profile==NATIVE else r["manifest"]
        t={"id":id_,"profile":profile,"variant":variant,"origin":r["origin"],
           "runtime_build":m["runtime_build"],"db":str(folder/db)}
        config["targets"].append(t);expected[id_]=r;folders[id_]=(folder,name)
    targets=registry(config,root)
    (root/"registry.json").write_text(json.dumps(config,indent=2)+"\n")
    before={k:sha_file(t["db"]) for k,t in targets.items()}
    def log(x):print(json.dumps(x,sort_keys=True,ensure_ascii=False),flush=True)
    snapshot=inventory(targets);log({"kind":"inventory",**snapshot})
    catalog=operations(targets)
    log({"kind":"operations","counts":{t["target"]:len(t["operations"]) for t in catalog["targets"]}})
    tests=[("skfem.poisson","engineering"),("pyscf.scf.RHF","science"),("jax.jit.grad","base"),("scipy.stats.norm.cdf","wasi")]
    for op,chosen in tests:
        q={"schema":QUERY,"allowed_targets":list(targets),"operations":[op],"source_bytes":512,
           "input_sizes":[],"output_sizes":[4096],"memory":None,"scratch_bytes":0}
        out=recommend(q,targets)
        assert out["selected_target"] is None
        eligible=[r["target"] for r in out["candidates"] if r["status"]!="held"]
        assert eligible==[chosen],out
        log({"kind":"advice","operation":op,"matching_targets":eligible,"candidates":out["candidates"]})
    q={"schema":QUERY,"allowed_targets":list(targets),"operations":["skfem.poisson"],"source_bytes":512,
       "input_sizes":[1024**2],"output_sizes":[4096],"memory":{"metric":"guest_linear_memory","minimum_bytes":256*1024**2},"scratch_bytes":0}
    out=recommend(q,targets)
    assert all(r["status"]=="held" for r in out["candidates"])
    assert "incomparable_memory_metric" in next(r["reasons"] for r in out["candidates"] if r["target"]=="engineering")
    assert "input_limit" in next(r["reasons"] for r in out["candidates"] if r["target"]=="wasi")
    log({"kind":"resource_rejection","all_held":True,"candidates":out["candidates"]})

    keys={}
    for id_,t in targets.items():
        original=expected[id_];folder,name=folders[id_]
        with open_target(t) as j:
            actual=j.result(original["job_id"])
            assert actual==original
            if t["profile"]==NATIVE:
                row=j.db.execute("SELECT payload FROM jobs WHERE job_id=?",(original["job_id"],)).fetchone()
                req=json.loads(row[0])
            else:
                m=original["manifest"];assert not m["inputs"]
                req={"execution_profile":CPU,"origin":t["origin"],"runtime_build":t["runtime_build"],
                     "request_id":original["request_id"],"source":name+".py","source_sha256":m["source_sha256"],
                     "inputs":[],"outputs":m["outputs"]}
            old=request_key(j,t,req,folder)
            new=request_key(j,t,{**req,"request_id":"read-only-reuse-"+id_},folder)
            assert new==old
            hit=lookup(j,t,new);assert hit["state"]=="hit" and hit["job_id"]==original["job_id"]
            assert hit["attempt_id"]==original["attempt_id"] and hit["result_sha256"]==original["result_sha256"]
            keys[id_]=new
            outputs=hit["verified_outputs"];assert outputs
            for item in outputs:
                name_=item["name"];dest=root/(id_+"-"+(name_ or "artifact")+".bin")
                if t["profile"]==NATIVE:export_output(j,hit["job_id"],dest,name_)
                else:j.export(hit["job_id"],name_,dest)
                assert sha_file(dest)==item["sha256"] and dest.stat().st_size==item["bytes"]
            if t["profile"]==NATIVE:
                changed={**req,"inputs":{**req["inputs"],"fuel":1}}
            else:
                changed={**req,"outputs":[{**req["outputs"][0],"max_bytes":req["outputs"][0]["max_bytes"]+1},*req["outputs"][1:]]}
            miss=lookup(j,t,request_key(j,t,changed,folder));assert miss["state"]=="miss"
            h=history(j,t,limit=1);assert len(h["jobs"])==1
            log({"kind":"reuse","target":id_,"new_request_id":"read-only-reuse-"+id_,"hit":hit,
                 "changed_contract":miss["state"],"exported_outputs":outputs,"history_read":True})
    with open_target(targets["engineering"]) as j:
        assert lookup(j,targets["engineering"],keys["base"])["state"]=="miss"
    after={k:sha_file(t["db"]) for k,t in targets.items()}
    assert before==after
    final=inventory(targets)
    assert {r["target"]:r["retained_jobs"] for r in snapshot["targets"]}=={r["target"]:r["retained_jobs"] for r in final["targets"]}
    log({"kind":"summary","registered_targets":4,"advice_cases":4,"resource_rejection":True,
         "verified_reuse_hits":4,"changed_contract_misses":4,"cross_target_miss":True,
         "database_sha256_unchanged":True,"database_sha256":after,"new_jobs":0,"guest_starts":0,"hosted_calls":0})
if __name__=="__main__":main()
