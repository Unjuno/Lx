from pathlib import Path
import json
from workload import read_workload,solve
from verify_workload import check_results
raw=Path(__file__).with_name("example.json").read_bytes()
cases=read_workload(raw); out=solve(cases)
cert=check_results(cases,out)
x=json.loads(raw)["cases"][0]; refused=[]
for label,c in (
 ("unbalanced",{**x,"offset_ghz":[0,1,4,6,8]}),
 ("negative-baseline",{**x,"power_uw_per_ghz":[1,2,-1,1,0]}),
 ("repeated",{**x,"offset_ghz":[0,1,1,2,3]}),
 ("even-grid",{**x,"offset_ghz":[0,1,2,3],"power_uw_per_ghz":[1,1,1,1]}),
 ("nonfinite",{**x,"power_uw_per_ghz":[1,1,float("nan"),1,1]}),
 ("boolean-power",{**x,"power_uw_per_ghz":[True,2,2,2,2]})):
    try:read_workload(json.dumps({"schema":1,"cases":[c]}).encode())
    except ValueError:refused.append(label)
    else:raise AssertionError(label)
print(json.dumps(dict(scope="host SciPy; no WASI",certificate=cert,refusals=refused),sort_keys=True))
