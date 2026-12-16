from pathlib import Path
import json
from workload import read_workload,solve
from verify_workload import check_results

raw=Path(__file__).with_name("example.json").read_bytes()
cases=read_workload(raw); out=solve(cases)
cert=check_results(cases,out)
x=json.loads(raw)["cases"][0]
rejections=[]
for label,case in (
 ("negative-depth",{**x,"depth_m":-1}),
 ("zero-time",{**x,"time_s":0}),
 ("nonpositive-diffusivity",{**x,"diffusivity_m2_s":-1}),
 ("nonpositive-conductivity",{**x,"conductivity_w_m_k":0}),
 ("tail-past-limit",{**x,"depth_m":0.240001}),
 ("nonfinite-step",{**x,"step_k":float("inf")}),
 ("bool-time",{**x,"time_s":True}),
):
    try: read_workload(json.dumps({"schema":1,"cases":[case]}).encode())
    except ValueError: rejections.append(label)
    else: raise AssertionError(label)
print(json.dumps(dict(scope="host SciPy only; no WASI",certificate=cert,refusals=rejections),sort_keys=True))
