"""Re-test two known L1 API gaps on the independent native-local-v1 profile."""
import argparse
import json
from pathlib import Path
import sys
import platform
import os

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"dispatch"))
from native_engine import Engine, PROFILE
from native_jobs import Jobs, digest
from native_bundles import pack_files
from native_cli import run_job
from prepare_wheels import select_wheel

CASES=[
    ("pyDOE3","extra-wheel-lock.json","import numpy as np\nimport pyDOE3 as d\nfrom scipy import stats\nassert d.__file__.startswith('/deps/')\nassert d.fullfact([2,3]).shape==(6,2)\na=d.lhs(3,samples=8,random_state=4)\nassert a.shape==(8,3) and np.all((a>=0)&(a<=1))\nassert abs(stats.norm.cdf(0)-0.5)<1e-14\nprint('pyDOE3 ok')"),
    ("numdifftools","extended-wheel-lock.json","import numdifftools as n\nfrom scipy.ndimage import gaussian_filter1d\nimport numpy as np\nassert n.__file__.startswith('/deps/')\nassert abs(float(n.Derivative(lambda x:x*x)(2))-4)<1e-6\nassert np.allclose(gaussian_filter1d(np.ones(5),1),1)\nprint('numdifftools ok')"),
]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--wheel-dir",type=Path,required=True);p.add_argument("--state-dir",type=Path,required=True);a=p.parse_args()
    a.state_dir.mkdir(mode=0o700)
    engine=Engine();jobs=Jobs(a.state_dir/"jobs.db",engine,create=True)
    def log(x):print(json.dumps(x,sort_keys=True,ensure_ascii=False),flush=True)
    log({"kind":"environment","scope":"independent_local_native_wasi","host_python":platform.python_version(),"logical_cpus":os.cpu_count(),**jobs.capabilities()})
    passed=0
    try:
        for name,lock,code in CASES:
            pin=next(r for r in json.loads((HERE/lock).read_text()) if r["name"]==name)
            wheel=a.wheel_dir/pin["filename"]
            assert wheel.stat().st_size==pin["bytes"]
            files,meta=select_wheel(wheel,pin["sha256"],"directory")
            raw=pack_files(files,"directory");data=jobs.put(raw)
            ref={"dataset_id":data["dataset_id"],"sha256":digest(raw),"format":"directory"}
            inputs={"dependencies":[ref],"retain_result":True}
            r=run_job(jobs,code,"native-api-"+name.lower(),inputs)
            ok=r["state"]=="succeeded" and r["stop_observed"] is True and r["result"]["stdout"]==name+" ok\n"
            assert run_job(jobs,code,"native-api-"+name.lower(),inputs)==r
            log({"kind":"case","name":name,"version":pin["version"],"wheel_sha256":pin["sha256"],"wheel_metadata":meta,"bundle_bytes":len(raw),"pass":ok,"result":r})
            passed+=ok
    finally:jobs.close()
    log({"kind":"summary","cases":len(CASES),"passed":passed,"hosted_calls":0})
    return 0 if passed==len(CASES) else 1
if __name__=="__main__":raise SystemExit(main())
