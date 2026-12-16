"""Host acceptance of genuine NumPy PCA; no LX guest."""
import json
from pathlib import Path
from unittest.mock import patch
import numpy as np
from workload import read_workload, solve
from verify_workload import check_results

raw=Path(__file__).with_name("example.json").read_bytes()
cases=read_workload(raw)
actual=solve(cases)
cert=check_results(cases,actual)
refusals=[]
base=json.loads(raw)["cases"][0]
for label,changed in (
  ("negative-weight",{**base,"weights":[-1,3,2,2,1,1]}),
  ("underflow-weight",{**base,"weights":[1e-12,3,2,2,1,1]}),
  ("only-one-positive",{**base,"weights":[1,0,0,0,0,0]}),
  ("boolean",{**base,"weights":[True,3,2,2,1,1]}),
  ("bad-shape",{**base,"samples":[[1,2]]*6}),
  ("nonfinite",{**base,"samples":[[1,2,float("inf")]]*6})):
    try:
        read_workload(json.dumps({"schema":1,"cases":[changed]}).encode())
    except ValueError:refusals.append(label)
    else:raise AssertionError(label)
with patch("numpy.linalg.eigh",side_effect=np.linalg.LinAlgError):
    failed=solve(cases[:1])["cases"][0]
    assert failed["status"]=="spectral-failure" and failed["top_projector"] is None
with patch("numpy.linalg.eigh",return_value=(np.array([-1.,1.,2.]),np.eye(3))):
    failed=solve(cases[:1])["cases"][0]
    assert failed["status"]=="non-psd" and failed["top_projector"] is None
print(json.dumps(dict(scope="host only; fault outcomes injected, not genuine eigensolver events",
                      certificate=cert,refusals=refusals,simulated=["spectral-failure","non-psd"]),sort_keys=True))
