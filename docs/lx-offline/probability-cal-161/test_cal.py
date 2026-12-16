"""Pinned-sklean host control, holdout leakage witnesses and negative tests."""
from hashlib import sha1
import copy
import json
from pathlib import Path
import sys
import types
import sklearn

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cal_extract import select
from cal_eval import compare
from cal_oracle import verify

root=Path(sys.argv[1])
support=Path(sys.argv[2])
nb=(support/"sklearn/naive_bayes.py").read_bytes()
assert sha1(b"blob %d\x00"%len(nb)+nb).hexdigest()=="0bb2daab25d0b43f584527e6a588cb567fa92bbd"

def executable(name,raw):
    module=types.ModuleType("sklearn."+name)
    module.__package__="sklearn"
    sys.modules[module.__name__]=module
    exec(compile(raw,module.__name__,"exec"),module.__dict__)
    return module

a=executable("_lx_cal_host",select(root))
b=executable("_lx_nb_host",nb)
def compute(d):
    return compare(b.GaussianNB,a.calibration_curve,a.brier_score_loss,d)
raw=(HERE/"cal-job.json").read_bytes()
d=json.loads(raw)
out=compute(d)
payload=json.dumps(out,separators=(",",":"),allow_nan=False).encode()
results=verify(raw,payload)
# Test labels may change metrics, but no learned value or forecast.
shift=copy.deepcopy(d)
for row in shift["test"]:
    row[2]=1-row[2]
new=compute(shift)
assert all(new[k]==out[k] for k in ("bin_rate","test_raw","test_adjusted","prevalence"))
assert abs(new["adjusted"]["brier"]-out["adjusted"]["brier"])>.01
# Changing calibration labels does change the fitted rates but never the raw forecast.
shift=copy.deepcopy(d)
for row in shift["calibration"]:
    row[2]=1-row[2]
assert compute(shift)["test_raw"]==out["test_raw"]
assert compute(shift)["bin_rate"]!=out["bin_rate"]
shift=copy.deepcopy(d);shift["test"][0][0]=shift["calibration"][0][0]
try: compute(shift)
except ValueError: pass
else: raise AssertionError("overlap accepted")
bad=[]
for name,value in [("test_raw",[0.]*32),("boundary",[[0],[0]]),
                   ("calibration_total",[9,10,11,10]),("prevalence",0.),("adjusted",out["raw"])]:
    bad.append(json.dumps(dict(out,**{name:value})).encode())
bad.append(b'{"raw":{},"raw":{}}')
for x in bad:
    try: verify(raw,x)
    except ValueError: continue
    raise AssertionError("accepted corrupt result")
print(json.dumps(dict(scope="host_probability_calibration_controls",synthetic=True,hosted=False,
                      guest_count=0,sklearn_support=sklearn.__version__,upstream_body="1.6.1",
                      heldout_label_invariance=True,overlap_rejected=True,
                      corrupt_rejections=len(bad),bytes=len(payload),verification=results),allow_nan=False))
