"""Host control with exact upstream estimator methods under host native linear algebra."""
import json
from pathlib import Path
from types import ModuleType
import sys
import sklearn.covariance
import scipy
from cov_extract import closure
from cov_eval import eval_covariance
from oracle import DATA,audit
pieces=closure(Path(__file__).with_name("upstream"))
for filename in ("sklearn/covariance/_empirical_covariance.py","sklearn/covariance/_shrunk_covariance.py"):
    name=filename[:-3].replace("/",".")
    m=ModuleType(name)
    m.__package__=name.rsplit(".",1)[0]
    exec(compile(pieces[filename],name,"exec"),m.__dict__)
    sys.modules[name]=m
model=sys.modules["sklearn.covariance._shrunk_covariance"].LedoitWolf
out=eval_covariance(model,DATA)
print(json.dumps(dict(host_sklearn_support=sklearn.__version__,host_scipy=scipy.__version__,
                       model_source="1.6.1",independent=audit(out),guest_count=0),sort_keys=True))
