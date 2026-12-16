from pathlib import Path
import json
from workload import read_workload,solve
from verify_workload import check_results
raw=Path(__file__).with_name("example.json").read_bytes()
cases=read_workload(raw); out=solve(cases)
cert=check_results(cases,out)
x=json.loads(raw)["cases"][0]; refuses=[]
for label,c in (("delta",{**x,"sigma_ghz":0,"gamma_ghz":0}),
 ("negative-width",{**x,"gamma_ghz":-1}),
 ("mixed-width-range",{**x,"gamma_ghz":5}),
 ("offset-outside-range",{**x,"offset_ghz":[6.0001]}),
 ("nonfinite",{**x,"offset_ghz":[float("inf")]}),
 ("boolean-width",{**x,"sigma_ghz":True}),
 ("too-many-points",{**x,"offset_ghz":[0]*14})):
    try: read_workload(json.dumps({"schema":1,"cases":[c]}).encode())
    except ValueError:refuses.append(label)
    else:raise AssertionError(label)
print(json.dumps(dict(scope="host SciPy; no WASI",certificate=cert,refusals=refuses),sort_keys=True))
