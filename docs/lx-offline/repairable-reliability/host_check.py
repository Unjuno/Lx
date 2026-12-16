from pathlib import Path
import base64,json
from workload import read_workload,solve
from verify_workload import check_results
from make_example import arr
raw=Path(__file__).with_name("example.json").read_bytes()
cases=read_workload(raw); result=check_results(cases,solve(cases))
a=json.loads(raw)["cases"][0]; b=base64.b64decode(a["rates_npy_base64"])
refused=[]
for label,c in (
 ("bad-dtype",{**a,"rates_npy_base64":base64.b64encode(b.replace(b"<i2",b">i2")).decode()}),
 ("rates-truncated",{**a,"rates_npy_base64":base64.b64encode(b[:-1]).decode()}),
 ("illegal-first-repair",{**a,"rates_npy_base64":arr([(16,1),(8,16)])}),
 ("one-way-repair",{**a,"rates_npy_base64":arr([(16,0),(8,0)])}),
 ("excessive-repair",{**a,"rates_npy_base64":arr([(16,0),(8,64)])}),
 ("rate-time-bound",{**a,"horizon_hours":24}),
 ("negative-horizon",{**a,"horizon_hours":-1}),
):
    try:read_workload(json.dumps({"schema":1,"cases":[c]}).encode())
    except ValueError:refused.append(label)
    else:raise AssertionError(label)
print(json.dumps(dict(scope="host SciPy/NumPy only",certificate=result,refusals=refused),sort_keys=True))
