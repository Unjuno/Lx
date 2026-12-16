"""Compare exact prior normal-route, profiling-only, and optimized normal-route receipts."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

BASE_SHA="02cdc409df319a3abac6e7c37e31efd9b32190dcba0fef971339d07e999c7980"
RESULT_SHA="adc5d259043a38f21e5027797063cd52e1c7433ccbe08cd0966f65a56803f773"
TRACE_RUNNER="d49ee532d039787702e5a8d28220ae72d48e7d93e2c5f3b0c0ef9c88068da865"
OPT_RUNNER="2f353fbabc331bfe1e0bfbc962ed9f6addfbaf157f64dfaab5db4c1293f52aee"
SHARED=("left.nc","right.nc","request.json","oracle.py","project-bundle.mjs","transfer-session.mjs",
        "python315-metered.wasm","python315.zip","shim/package.json")
LIMITS=("initial_memory_mib","max_memory_mib","fuel_cap","stdout_cap","stderr_cap","python_version")


def require(ok,what):
    if not ok:
        raise ValueError(what)


def read(path):
    blob=path.read_bytes()
    return sha256(blob).hexdigest(),json.loads(blob)


def compare(original,trace,optimized):
    (sha,a),(sha_t,t),(sha_o,b)=map(read,(original,trace,optimized))
    require(sha==BASE_SHA,"published normal baseline")
    require(t["runner"]==TRACE_RUNNER and b["runner"]==OPT_RUNNER,"fixed variants")
    require(all(d["verified"] and d["exit_code"]==0 and d["termination"] is None and
                d["instances"]==1 and d["state"]=="terminal" for d in (a,t,b)),"single passed terminal")
    require(not (a["stderr"] or b["stderr"]),"ordinary route emitted unexpected stderr")
    shared=set(SHARED)|{key for key in a["sha256"] if key.startswith("shim/dist/")}
    for key in shared:
        require(a["sha256"][key]==t["sha256"][key]==b["sha256"][key],"shared input "+key)
    for key in LIMITS:
        require(a[key]==t[key]==b[key],"identical limits "+key)
    require(a["sha256"]["site-wasi-runtime.mjs"]==b["sha256"]["site-wasi-runtime.mjs"] and
            a["sha256"]["site-wasi-runtime.mjs"]!=t["sha256"]["site-wasi-runtime.mjs"],"loader scope")
    require(a["stdout"]==t["stdout"]==b["stdout"] and
            sha256(b["stdout"].encode()).hexdigest()==RESULT_SHA,"typed output byte parity")
    points=t["fuelTrace"]
    order=t["phase_order"]
    require(len(points)==len(order)==9 and
            t["stderr"]=="".join("LX_PROFILE:"+tag+"\n" for tag in order),"profiling transport")
    dd=[end-start for start,end in zip([0,*points],[*points,t["fuel_used"]])]
    require(all(x>0 for x in dd) and sum(dd)==t["fuel_used"],"fuel partition")
    saved=a["fuel_used"]-b["fuel_used"]
    return dict(original_fuel=a["fuel_used"],optimized_fuel=b["fuel_used"],absolute_saved=saved,
                percent_saved=100*saved/a["fuel_used"],original_uninstrumented_elapsed_s=a["elapsed_s"],
                optimized_uninstrumented_elapsed_s=b["elapsed_s"],
                limits={k:a[k] for k in LIMITS},typed_output_sha256=RESULT_SHA,verified_cells=b["oracle"]["cells"],
                trace_fuel=t["fuel_used"],trace_overhead_vs_baseline=t["fuel_used"]-a["fuel_used"],
                trace_per_phase=dict(zip([*order,"result_and_shutdown"],dd)),
                receipts={"published_normal_baseline":sha,"trace":sha_t,"optimized":sha_o})


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for key in ("original","trace","optimized"):
        p.add_argument(key,type=Path)
    print(json.dumps(compare(**vars(p.parse_args())),sort_keys=True,indent=2))
