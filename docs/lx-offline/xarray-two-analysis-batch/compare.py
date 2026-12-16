"""Check like-for-like WASI fuel across original individual and batched jobs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

PINS={
    "alignment":"b3e0e2384a30b2caf8e43cc1b2a2b798e69a02b6c2697583a960f07b11c323ce",
    "weighted":"d4fc9c7627c73f75861c10a242d90e5881f344946e77f1ee01bcccc154528ff4",
}
RUNNER="0d4da15b0404ad2edc92e48e4b23ea94aca5ac2042e2ce4e5c8771679926701f"
INPUTS={
    "alignment":{"left.nc":"left.nc","right.nc":"right.nc","request.json":"areq.json"},
    "weighted":{"fixture.nc":"weighted.nc","request.json":"wreq.json"},
}


def require(ok,which):
    if not ok:
        raise ValueError(which)


def read(path,expected=None):
    b=path.read_bytes()
    h=sha256(b).hexdigest()
    require(expected is None or expected==h,"fixed baseline hash")
    t=json.loads(b)
    require(t["verified"] and t["exit_code"]==0 and t["instances"]==1 and
            t["termination"] is None and not t["stderr"] and t["state"]=="terminal",
            "terminal success required")
    return h,t


def compare(alignment,weighted,batch):
    prior={lane:read(path,PINS[lane])[1] for lane,path in (("alignment",alignment),("weighted",weighted))}
    h,d=read(batch)
    require(d["runner"]==RUNNER,"batch gate identity")
    output=json.loads(d["stdout"])
    require(type(output.get("schema")) is int and output["schema"]==1,"batch schema")
    hashes={}
    for lane,other in prior.items():
        for k in ("fuel_cap","initial_memory_mib","max_memory_mib","stdout_cap","stderr_cap","python_version"):
            require(other[k]==d[k],"same limits")
        shared={k for k in other["sha256"] if k.startswith("shim/")}|{
            "project-bundle.mjs","transfer-session.mjs","site-wasi-runtime.mjs","python315.zip","python315-metered.wasm"}
        require(all(other["sha256"][k]==d["sha256"][k] for k in shared),"same runtime")
        for original,reused in INPUTS[lane].items():
            require(other["sha256"][original]==d["sha256"][reused],"same exact input")
        v=json.dumps(output[lane],sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
        require(v==other["stdout"] and d["oracle"][lane]["byte_parity"],"typed results differ")
        hashes[lane]=sha256(v.encode()).hexdigest()
    cold=sum(i["fuel_used"] for i in prior.values())
    warm=d["fuel_used"]
    return dict(fuel_individual={k:v["fuel_used"] for k,v in prior.items()},fuel_individual_total=cold,
                fuel_batch=warm,fuel_saved=cold-warm,percent_saved=100*(cold-warm)/cold,
                mean_fuel_per_analysis_individual=cold/2,mean_fuel_per_analysis_batch=warm/2,
                batch_seconds=d["elapsed_s"],batch_stdout_bytes=len(d["stdout"].encode()),
                batch_headroom=d["fuel_cap"]-warm,batch_terminal=h,
                preserved_nested_stdout_sha256=hashes)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("alignment","weighted","batch"):
        p.add_argument(k,type=Path)
    print(json.dumps(compare(**vars(p.parse_args())),sort_keys=True,indent=2))
