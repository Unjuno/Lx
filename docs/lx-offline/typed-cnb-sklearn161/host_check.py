from pathlib import Path
import json,sys,types
import sklearn.preprocessing,sklearn.metrics,sklearn.metrics._base,scipy
from oracle import F,audit
from cnb_extract import closure
from rank_extract import pack_sources
from class_eval import evaluate
h=Path(__file__).resolve().parent
data=pack_sources(h/"upstream");data.update(closure(h/"upstream"))
for path in ("sklearn/preprocessing/_label.py","sklearn/naive_bayes.py","sklearn/metrics/_base.py","sklearn/metrics/_ranking.py"):
    name=path[:-3].replace("/",".")
    m=types.ModuleType(name);m.__package__=name.rsplit(".",1)[0]
    exec(compile(data[path],name,"exec"),m.__dict__)
    sys.modules[name]=m
    if name=="sklearn.preprocessing._label":
        sklearn.preprocessing.LabelBinarizer=m.LabelBinarizer
        sklearn.preprocessing.label_binarize=m.label_binarize
from sklearn.naive_bayes import ComplementNB
from sklearn.metrics._ranking import average_precision_score,roc_auc_score
print(json.dumps(dict(host_sklearn=sklearn.__version__,host_scipy=scipy.__version__,source="1.6.1",
                       guest_count=0,**audit(evaluate(ComplementNB,average_precision_score,roc_auc_score,(h/"fixture.json").read_bytes()))),sort_keys=True))
