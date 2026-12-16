from pathlib import Path
import json,sys,types
import sklearn.mixture,scipy
from oracle import FIX,audit
from gmm_extract import closure
from gmm_eval import evaluate
data=closure(Path(__file__).with_name("upstream"))
for n in ("_base","_gaussian_mixture"):
    name="sklearn.mixture."+n
    m=types.ModuleType(name)
    m.__package__=name.rsplit(".",1)[0]
    exec(compile(data["sklearn/mixture/"+n+".py"],name,"exec"),m.__dict__)
    sys.modules[name]=m
from sklearn.mixture._gaussian_mixture import GaussianMixture
print(json.dumps(dict(host_sklearn=sklearn.__version__,host_scipy=scipy.__version__,
                       source="1.6.1",guest_count=0,**audit(evaluate(GaussianMixture,FIX))),sort_keys=True))
