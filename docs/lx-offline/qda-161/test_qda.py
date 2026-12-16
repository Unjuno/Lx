"""Host oracle comparison for exact upstream class bodies and risky edge cases."""
import copy
import json
import sys
import types
from pathlib import Path
import sklearn

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from qda_extract import select
from qda_eval import compute
from qda_check import verify
from qda_oracle import reference

name="sklearn._lx_qda_host"
module=types.ModuleType(name)
module.__package__="sklearn"
sys.modules[name]=module
exec(compile(select(Path(sys.argv[1])),"sklearn161_discriminant_analysis","exec"),module.__dict__)
raw=(HERE/"qda-job.json").read_bytes()
data=json.loads(raw)
estimator=module.QuadraticDiscriminantAnalysis
result=compute(estimator,data)
payload=json.dumps(result,separators=(",",":"),allow_nan=False).encode()
checked=verify(raw,payload)
# Detect genuine changes caused by independent priors and regularization.
uniform=dict(data,multiclass_priors=[1/3]*3,binary_priors=[.5,.5])
regularization=dict(data,reg_param=0.)
diff1=abs(compute(estimator,uniform)["multi"]["prob"][3][0]-result["multi"]["prob"][3][0])
diff2=abs(compute(estimator,regularization)["multi"]["cov"][0][0][0]-result["multi"]["cov"][0][0][0])
assert diff1>.01 and diff2>.01
bad=[]
for field,index in [("predicted",0),("cov",0),("log_prob",0),("scores",0),("prob",0)]:
    corrupt=copy.deepcopy(result)
    corrupt["multi"][field][index]=False
    bad.append(json.dumps(corrupt).encode())
bad.append(b'{"multi":{},"multi":{},"binary":{}}')
for v in bad:
    try: verify(raw,v)
    except ValueError: continue
    raise AssertionError("accepted corrupt witness")
print(json.dumps(dict(scope="host_qda_rational_controls",sklearn_support=sklearn.__version__,
                      upstream_body="1.6.1",guest_count=0,hosted=False,bytes=len(payload),
                      shifted_query_probability=diff1,shifted_covariance=diff2,
                      corrupt_rejections=len(bad),verification=checked),allow_nan=False))
