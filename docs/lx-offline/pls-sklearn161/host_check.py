from pathlib import Path
import json,sys,types
import scipy,sklearn,sklearn.cross_decomposition
from oracle import D,audit
from pls_extract import closure,P
from pls_eval import evaluate
name="sklearn.cross_decomposition._pls"
m=types.ModuleType(name)
m.__package__=name.rsplit(".",1)[0]
data=closure(Path(__file__).with_name("upstream"))
exec(compile(data[P],name,"exec"),m.__dict__)
print(json.dumps(dict(host_sklearn=sklearn.__version__,host_scipy=scipy.__version__,
                       source="1.6.1",guest_count=0,**audit(evaluate(m.PLSRegression,D))),sort_keys=True))
