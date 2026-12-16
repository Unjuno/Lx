"""Independently read saved tree text and compare normal project receipts."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

ORACLE="d6da309c5e2ea3fc669def7a4a2079c0c2c289861dfce59f09d1d3274f82704c"

def sha(b):return sha256(b).hexdigest()

def main():
    args=sys.argv[1:]
    assert len(args) in (3,4)
    oracle,input_path,fit_folder=map(Path,args[:3])
    src=oracle.read_bytes()
    assert sha(src)==ORACLE
    lib={};exec(compile(src,"pinned_independent_tree_oracle.py","exec"),lib)
    fixture=input_path.read_bytes()
    spec=json.loads(fixture)
    fit=json.loads((fit_folder/"certificate.json").read_bytes())
    assert fit["action"]=="fit" and sha(fixture)==fit["input_sha256"]
    reload=None
    if len(args)==4:
        fresh=Path(args[3])
        reload=json.loads((fresh/"certificate.json").read_bytes())
        assert reload["action"]=="predict" and fit["runtime_build"]==reload["runtime_build"]
        assert all(fit[k]!=reload[k] for k in ("job_id","request_id","project_id","request_fingerprint"))
    evidence=[]
    for j,f in zip(spec["jobs"],fit["jobs"],strict=True):
        model=(fit_folder/("model_"+j["id"]+".txt")).read_bytes()
        assert sha(model)==f["model_sha256"] and f["id"]==j["id"] and f["objective"]==j["objective"]
        expected,leaf,missing=lib["evaluate_text"](model.decode("ascii"),j["predict"]["rows"])
        error=max(abs(a-b) for a,b in zip(expected,f["predictions"],strict=True))
        assert error<=2e-10 and sha(bytes(v for r in leaf for v in r))==f["leaf_sha256"]
        assert sha(b"".join(struct.pack(">d",v) for v in f["predictions"]))==f["score_sha256"]
        if j["objective"]=="binary": assert missing>0
        if reload:
            got=next(r for r in reload["jobs"] if r["id"]==j["id"])
            assert all(got[k]==f[k] for k in ("source","score_sha256","leaf_sha256","predictions","model_sha256","trees","objective"))
        evidence.append(dict(job_id=j["id"],objective=j["objective"],training_rows=len(j["train"]["rows"]),
                             predictions=len(expected),trees=f["trees"],leaf_assignments=sum(map(len,leaf)),
                             missing_visits=missing,oracle_max_error=error,model_sha256=sha(model),model_bytes=len(model),
                             score_sha256=f["score_sha256"],leaf_sha256=f["leaf_sha256"]))
    print(json.dumps(dict(runtime=fit["runtime_build"],fit_job=fit["job_id"],
                         fresh_job=reload["job_id"] if reload else None,prediction_bytes_identical_in_fresh_guest=bool(reload),
                         source_input_sha256=sha(fixture),jobs=evidence),indent=2))

if __name__=="__main__":main()
