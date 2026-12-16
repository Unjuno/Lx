from pathlib import Path
import json
from workload import read_workload,solve
from verify_workload import check_results
raw=Path(__file__).with_name("example.json").read_bytes()
cases=read_workload(raw); out=solve(cases)
cert=check_results(cases,out)
base=json.loads(raw)["cases"][0]
reject=[]
for label,case in (("asymmetric",{**base,"conductance":[[0,3],[2,0]]}),
 ("nonzero-diagonal",{**base,"conductance":[[1,3],[3,0]]}),
 ("negative-rate",{**base,"conductance":[[0,-1],[-1,0]]}),
 ("bad-mass",{**base,"state_masses":[0,3]}),("negative-time",{**base,"time_s":-1}),
 ("beyond-rate-time",{**base,"time_s":9}),("unnormalized",{**base,"initial":[1,0.01]})):
    try:
        read_workload(json.dumps({"schema":1,"cases":[case]}).encode())
    except ValueError:reject.append(label)
    else:raise AssertionError(label)
print(json.dumps(dict(scope="host NumPy; no WASI",certificate=cert,refusals=reject),sort_keys=True))
