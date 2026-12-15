"""Local end-to-end acceptance of one portable source on both WASI profiles.

Uses a fresh synthetic DB and a restored local Worker with mock storage.
No hosted endpoint, network transfer, credentials, or production data.
"""
import argparse
import base64
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"dispatch"))
from portable_plan import SITE_PROFILE,SITE_BUILD,NATIVE_PROFILE,NATIVE_BUILD,select
from portable_run import Portable
from native_jobs import Jobs,digest

DATA=b'{"x":[1,2,3]}'
SOURCE="""from __future__ import annotations
import json,numpy as np
with open('/work/input-data.bin') as f:
    x=np.array(json.load(f)['x'],dtype=np.int64)
assert x.tolist()==[1,2,3]
lx_emit('summary',json.dumps({'sum':int(x.sum())},separators=(',',':')).encode())
print('portable ok')
"""
ADVANCED="""from scipy import stats
assert abs(stats.norm.cdf(0)-.5)<1e-14
lx_emit('summary',b'{"cdf":0.5}')
print('stats ok')
"""
DUPLICATE="""import numpy as np
assert np.array([42]).tolist()==[42]
lx_emit('summary',b'42')
try:
    lx_emit('summary',b'43')
except ValueError:
    pass
"""
def log(r):print(json.dumps(r,sort_keys=True,ensure_ascii=False),flush=True)
def b64(raw):return base64.b64encode(raw).decode("ascii")

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--state-dir",type=Path,required=True);p.add_argument("--restored-l1",type=Path,required=True);a=p.parse_args()
    root=a.state_dir.resolve();root.mkdir(mode=0o700)
    db=root/"native.db";j=Jobs(db,create=True)
    try:
        h=j.put(DATA)["dataset_id"]
        native_origin=j.origin
        assert j.pinned_build==NATIVE_BUILD
    finally:j.close()
    binding={"name":"data","dataset_id":h,"offset":0,"length":len(DATA),"sha256":digest(DATA)}
    targets=[
        {"id":"small","profile":SITE_PROFILE,"origin":"https://example.invalid/mcp","runtime_build":SITE_BUILD,"scope":"local_candidate_test","datasets":[binding],"bundles":[]},
        {"id":"large","profile":NATIVE_PROFILE,"origin":native_origin,"runtime_build":NATIVE_BUILD,"scope":"local_native","datasets":[binding],"bundles":[]},
    ]
    req={"schema":"lx.portable_job/v1","request_id":"common","code":SOURCE,"requirements":[{"operation":"numpy.ndarray"}],
         "inputs":[{"name":"data","sha256":digest(DATA),"bytes":len(DATA)}],"outputs":[{"name":"summary","max_bytes":32}],
         "minimum_guest_memory_bytes":0,"scratch_bytes":0,"allowed_targets":["small","large"]}
    base={"schema":"lx.portable_job/v1","inputs":[],"outputs":[{"name":"summary","max_bytes":32}],
          "minimum_guest_memory_bytes":0,"scratch_bytes":0,"requirements":[{"operation":"numpy.ndarray"}]}
    empty=[{**t,"datasets":[]} for t in targets]
    cases=[
        ("common-site",{**req,"request_id":"common-site"},targets,"small","succeeded",b'{"sum":6}'),
        ("common-native",{**req,"request_id":"common-native","allowed_targets":["large","small"]},targets,"large","succeeded",b'{"sum":6}'),
        ("native-stats",{**base,"request_id":"native-stats","code":ADVANCED,"requirements":[{"operation":"scipy.stats.norm.cdf"}],"allowed_targets":["small","large"]},empty,"large","succeeded",b'{"cdf":0.5}'),
        ("duplicate-site",{**base,"request_id":"duplicate-site","code":DUPLICATE,"allowed_targets":["small","large"]},empty,"small","failed",None),
        ("duplicate-native",{**base,"request_id":"duplicate-native","code":DUPLICATE,"allowed_targets":["large","small"]},empty,"large","failed",None),
    ]
    log({"kind":"environment","scope":"local_portable_acceptance","site_build":SITE_BUILD,"native_build":NATIVE_BUILD,
         "native_origin":native_origin,"host_python":platform.python_version(),"host_platform":platform.platform(),
         "logical_cpus":os.cpu_count(),"hosted_calls":0})
    site_cases=[];by_name={}
    for name,r,t,chosen,state,expected in cases:
        selected=select(r,t);assert selected["selected_target"]==chosen
        by_name[name]=(r,t,selected,state,expected)
        log({"kind":"selection","name":name,"selected_target":chosen,"profile":selected["profile"],"request_sha256":selected["request_sha256"],
             "workflow_sha256":selected["workflow_sha256"],"considered":selected["considered"]})
        if chosen=="small":
            p=Portable(root/(name+".db"),r,t)
            try:reservation=p.reserve_test()
            finally:p.close()
            q=Portable(root/(name+".db"),r,t)
            try:
                held=q.reserve_test()
                assert held["state"]=="held" and held["action"]["tool"]=="runner_request_receipt"
                assert held["action"]["arguments"]["expected_fingerprint"]==reservation["expected_fingerprint"]
            finally:q.close()
            site_cases.append({"name":name,"reservation":reservation,
                "fixtures":[{"dataset_id":h,"base64":b64(DATA)}] if r["inputs"] else [],
                "expected_state":state,"expected_outputs":{"summary":b64(expected)} if expected else {}})
    held=select({**base,"request_id":"unsupported","code":"print('unused')","requirements":[{"operation":"torch.Tensor"}],"allowed_targets":["small","large"]},empty)
    assert held["state"]=="held" and "action" not in held
    log({"kind":"held","name":"unsupported","considered":held["considered"],"guest_starts":0})
    casefile=root/"site-cases.json";casefile.write_text(json.dumps(site_cases,ensure_ascii=False)+"\n")
    site_log=root/"site-results.jsonl"
    with site_log.open("xb") as f:
        subprocess.run(["node","--expose-gc",str(HERE/"verify_portable_site.mjs"),str(a.restored_l1.resolve()),str(casefile)],stdout=f,check=True)
    actual={}
    for line in site_log.read_text().splitlines():
        x=json.loads(line)
        if x["kind"]!="case":continue
        r,t,sel,state,expected=by_name[x["name"]]
        p=Portable(root/(x["name"]+".db"),r,t)
        try:
            out=p.collect_test(x["origin"],x["receipt"],x["result"])
            assert out["state"]==("completed" if state=="succeeded" else "failed")
            assert p.reserve_test()["state"]=="idle_or_blocked"
            assert p.result()["result"]==x["result"] and p.result()["execution_started"] is False
        finally:p.close()
        log({"kind":"site_case",**{k:v for k,v in x.items() if k!="kind"},"journal_state":out["state"]})
        actual[x["name"]]=x["outputs"].get("summary")
    assert len(actual)==2
    native_count=0
    for name,r,t,chosen,state,expected in cases:
        if chosen!="large":continue
        selected=by_name[name][2]
        path=root/(name+".db")
        p=Portable(path,r,t)
        try:
            # One action persists the intent and submits without a guest start.
            paused=p.run_native(db,max_actions=1)
            assert paused["state"]=="paused"
        finally:p.close()
        p=Portable(path,r,t)
        try:
            out=p.run_native(db,max_actions=3)
            assert out["state"]==("completed" if state=="succeeded" else "failed"),out
            repeated=p.run_native(db,max_actions=3)
            assert repeated["state"]==out["state"] and repeated["action_count"]==0
            collected=p.result(); assert collected["state"]==out["state"] and collected["execution_started"] is False
        finally:p.close()
        j=Jobs(db)
        try:
            rid=selected["action"]["request_id"]
            receipt=j.receipt(rid);result=j.result(receipt["job_id"])
            assert result["state"]==state and result["stop_observed"] is True
            assert collected["result"]==result
            assert receipt["attempt_id"]==result["attempt_id"]
            native_count+=1
            assert j.db.execute("SELECT count(*) FROM jobs").fetchone()[0]==native_count
            outputs={}
            if expected:
                m=result["result"]["binary_outputs"][0]
                raw=b"".join(base64.b64decode(j.read_output(result["job_id"],off,min(8192,m["bytes"]-off),"summary")["base64"],validate=True)
                            for off in range(0,m["bytes"],8192))
                assert raw==expected and digest(raw)==m["sha256"]
                outputs["summary"]=b64(raw)
            else:assert "binary_outputs" not in result["result"]
            actual[name]=outputs.get("summary")
            log({"kind":"native_case","name":name,"receipt":receipt,"result":result,"outputs":outputs,"guest_starts":1,"repeat_extra_starts":0,"journal_state":out["state"]})
        finally:j.close()
    assert actual["common-native"]==actual["common-site"]==b64(b'{"sum":6}')
    log({"kind":"summary","cases":len(cases),"expected_outcomes_matched":len(cases),"cross_profile_bytes_equal":True,
         "output_sha256":digest(b'{"sum":6}'),"unverified_request_held":True,
         "site_guest_starts":2,"native_guest_starts":3,"repeat_extra_starts":0,"hosted_calls":0})

if __name__=="__main__":main()
