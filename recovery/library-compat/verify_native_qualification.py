"""Qualify one previously untested native dependency combination, then reuse it.

Fixed synthetic scientific computations only; separate disposable local store.
No hosted calls. The two official wheels use the repository's existing pins.
"""
import argparse
import json
import os
from pathlib import Path
import platform
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"dispatch"))
from native_jobs import Jobs,digest
from native_bundles import pack_files
from native_engine import PROFILE
from native_qualification import SCHEMA,run_probe,load_verified
from portable_plan import select
from portable_run import Portable
from prepare_wheels import select_wheel

PROBE="""import json,numpy as np,pyDOE3 as d,numdifftools as n
assert d.__file__.startswith('/deps/') and n.__file__.startswith('/deps/')
a=d.fullfact([2,3])
v=float(n.Derivative(lambda x:x*x)(2.0))
assert a.shape==(6,2) and abs(v-4.0)<1e-6
lx_emit('answer',json.dumps({'rows':len(a),'derivative':round(v,6)},sort_keys=True,separators=(',',':')).encode())
print('joint probe ok')
"""
NEXT="""import json,numpy as np,pyDOE3 as d,numdifftools as n
assert d.__file__.startswith('/deps/') and n.__file__.startswith('/deps/')
a=d.fullfact([3,4])
v=float(n.Derivative(lambda x:x*x*x)(2.0))
assert a.shape==(12,2) and abs(v-12.0)<1e-6
lx_emit('answer',json.dumps({'rows':len(a),'derivative':round(v,6)},sort_keys=True,separators=(',',':')).encode())
print('joint workload ok')
"""
def log(x):print(json.dumps(x,sort_keys=True,ensure_ascii=False),flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wheel-dir",type=Path,required=True);p.add_argument("--state-dir",type=Path,required=True)
    a=p.parse_args();root=a.state_dir.resolve();root.mkdir(mode=0o700)
    db=root/"jobs.db";jobs=Jobs(db,create=True);files={};packages=[]
    try:
        for name,lock in (("pyDOE3","extra-wheel-lock.json"),("numdifftools","extended-wheel-lock.json")):
            pin=next(x for x in json.loads((HERE/lock).read_text()) if x["name"]==name)
            path=a.wheel_dir/pin["filename"];assert path.stat().st_size==pin["bytes"]
            selected,meta=select_wheel(path,pin["sha256"],"directory")
            assert not (set(files)&set(selected))
            files.update(selected);packages.append(meta)
        raw=pack_files(files,"directory");bundle=jobs.put(raw)["dataset_id"]
        t={"id":"native","profile":PROFILE,"origin":jobs.origin,"runtime_build":jobs.pinned_build,
           "scope":"local_native","datasets":[],"bundles":[{"format":"directory","dataset_id":bundle}]}
        log({"kind":"environment","scope":"independent_local_native_wasi","host_python":platform.python_version(),
             "host_platform":platform.platform(),"logical_cpus":os.cpu_count(),**jobs.capabilities()})
        log({"kind":"bundle","dataset_id":bundle,"bytes":len(raw),"files":len(files),"packages":packages})
    finally:jobs.close()
    req={"schema":"lx.portable_job/v1","request_id":"joint-probe","code":PROBE,"requirements":[
        {"distribution":"pyDOE3","version":"1.0.4","operation":"factorial design"},
        {"distribution":"numdifftools","version":"0.9.41","operation":"numerical derivative"}],
        "inputs":[],"outputs":[{"name":"answer","max_bytes":128}],
        "minimum_guest_memory_bytes":0,"scratch_bytes":0,"allowed_targets":["native"]}
    raw_expected=b'{"derivative":4.0,"rows":6}'
    probe={"schema":SCHEMA,"request":req,"target":t,
           "expected":{"stdout":"joint probe ok\n","outputs":[{"name":"answer","bytes":len(raw_expected),"sha256":digest(raw_expected)}]}}
    probe_path=root/"probe.json";probe_path.write_text(json.dumps(probe,indent=2)+"\n")
    target_path=root/"targets.json";target_path.write_text(json.dumps([t],indent=2)+"\n")
    later={**req,"request_id":"joint-workload","code":NEXT};(root/"request.json").write_text(json.dumps(later,indent=2)+"\n")
    before=select(later,[t]);assert before["state"]=="held"
    log({"kind":"before","plan":before})
    journal=root/"probe.db"
    paused=run_probe(probe,db,journal,max_actions=1);assert paused["workflow"]["state"]=="paused"
    log({"kind":"probe_reserved","state":"paused","execution_started":False})
    out=run_probe(probe,db,journal,max_actions=3);assert out["evidence"]["state"]=="pass",out
    log({"kind":"qualification","evidence":out["evidence"],"workflow":out["workflow"]})
    refs=[(probe_path,db)]
    assert load_verified(refs)==[out["evidence"]]
    after=select(later,[t],refs);assert after["state"]=="planned"
    log({"kind":"after","plan":after})
    p=Portable(root/"workload.db",later,[t],refs)
    try:
        outcome=p.run_native(db,max_actions=4);assert outcome["state"]=="completed",outcome
        result=p.result();assert result["state"]=="completed"
        assert p.run_native(db,max_actions=4)["action_count"]==0
    finally:p.close()
    j=Jobs(db)
    try:
        r=result["result"];m=r["result"]["binary_outputs"][0];expected=b'{"derivative":12.0,"rows":12}'
        assert m["sha256"]==digest(expected) and m["bytes"]==len(expected)
        import base64
        assert base64.b64decode(j.read_output(r["job_id"],0,m["bytes"],"answer")["base64"])==expected
        assert j.db.execute("SELECT count(*) FROM jobs").fetchone()[0]==2
        log({"kind":"workload","result":result,"expected_output":expected.decode(),"repeat_extra_jobs":0})
        # A changed probe oracle is not the same qualification and cannot
        # silently reuse a successful result under the old request identity.
        import copy
        changed=copy.deepcopy(probe);changed["expected"]["outputs"][0]["sha256"]="0"*64
        from native_qualification import verify_result
        assert verify_result(j,changed)["state"]=="held"
        assert j.db.execute("SELECT count(*) FROM jobs").fetchone()[0]==2
    finally:j.close()
    again=run_probe(probe,db,journal,max_actions=4)
    assert again["workflow"]["action_count"]==0 and again["evidence"]==out["evidence"]
    log({"kind":"summary","joint_library_count":2,"unknown_before":True,"qualified_after":True,
         "probe_and_workload_passed":True,"changed_oracle_held":True,"retained_job_count":2,
         "repeat_extra_jobs":0,"hosted_calls":0})
if __name__=="__main__":main()
