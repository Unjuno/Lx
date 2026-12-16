import json
from pathlib import Path
import sys
from types import ModuleType
import sklearn.metrics
import sklearn.preprocessing
from rank_extract import pack_sources
from rank_eval import observe
from oracle import FIXTURE,audit
p=pack_sources(Path(__file__).with_name("upstream"))
for n in ("sklearn/preprocessing/_label.py","sklearn/metrics/_base.py","sklearn/metrics/_ranking.py"):
    key=n[:-3].replace("/",".")
    m=ModuleType(key)
    m.__package__=key.rsplit(".",1)[0]
    exec(compile(p[n],key,"exec"),m.__dict__)
    sys.modules[key]=m
    if n.endswith("_label.py"):
        sklearn.preprocessing.label_binarize=m.label_binarize
rank=sys.modules["sklearn.metrics._ranking"]
out=observe((rank.average_precision_score,rank.roc_auc_score,rank.precision_recall_curve,rank.roc_curve),FIXTURE)
size=len(json.dumps(out,allow_nan=False,separators=(",",":")).encode())+1
assert size<4000
print(json.dumps(dict(host_support_sklearn=sklearn.__version__,model_sources="1.6.1",stdout_bytes=size,
                       independent=audit(out)),sort_keys=True))
