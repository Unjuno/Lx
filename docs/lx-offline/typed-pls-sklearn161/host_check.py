from pathlib import Path
import json,sys,types
import scipy,sklearn,sklearn.cross_decomposition,sklearn.impute
from oracle import audit
from pipe_extract import closure,P
from pipe_eval import evaluate
here=Path(__file__).resolve().parent
data=closure(here/"upstream")
classes=[]
for src,name,n in [("sklearn/impute/_base.py","sklearn.impute._base","SimpleImputer"),(P,"sklearn.cross_decomposition._pls","PLSRegression")]:
    m=types.ModuleType(name)
    m.__package__=name.rsplit(".",1)[0]
    exec(compile(data[src],name,"exec"),m.__dict__)
    classes.append(getattr(m,n))
print(json.dumps(dict(host_sklearn=sklearn.__version__,host_scipy=scipy.__version__,source="1.6.1",
                       guest_count=0,**audit(evaluate(*classes,(here/"fixture.json").read_bytes()))),sort_keys=True))
