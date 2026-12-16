from pathlib import Path
import json
from unittest.mock import patch
from scipy.linalg import _basic
from workload import read_workload,solve
from verify_workload import check_results

raw=Path(__file__).with_name("example.json").read_bytes()
cases=read_workload(raw)
with patch.object(_basic,"get_lapack_funcs",wraps=_basic.get_lapack_funcs) as selector:
    out=solve(cases)
    actual=[call.args[0][0] for call in selector.call_args_list]
    assert actual==["gtsv","gbsv","ptsv","pbsv","gtsv","pbsv"]
result=check_results(cases,out)
x=json.loads(raw)["cases"][0]
reject=[]
for label,case in (
 ("bad-band-length",{**x,"bands":[[1],[1],[1]]}),
 ("padding-in-input",{**x,"bands":[[0]+x["bands"][0],*x["bands"][1:]]}),
 ("forged-symmetric-width",{**x,"kind":"symmetric-lower"}),
 ("nonfinite-rhs",{**x,"rhs":[[float("inf"),0],*x["rhs"][1:]]}),
 ("boolean-n",{**x,"n":True}),
 ("too-wide",{**x,"upper":3}),
):
    try:
        read_workload(json.dumps({"schema":1,"cases":[case]}).encode())
    except ValueError:reject.append(label)
    else:raise AssertionError(label)
print(json.dumps(dict(scope="host SciPy; no WASI",certificate=result,refusals=reject,observed_lapack_dispatch=actual),sort_keys=True))
