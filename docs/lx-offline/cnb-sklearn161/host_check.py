from pathlib import Path
import json,sys,types
import sklearn.preprocessing,scipy
from oracle import FIX,audit
from cnb_extract import closure
from cnb_eval import evaluate
data=closure(Path(__file__).with_name("upstream"))
n="sklearn.naive_bayes";m=types.ModuleType(n);m.__package__="sklearn"
p="sklearn.preprocessing._label";label=types.ModuleType(p);label.__package__="sklearn.preprocessing"
exec(compile(data["sklearn/preprocessing/_label.py"],p,"exec"),label.__dict__)
sklearn.preprocessing.LabelBinarizer=label.LabelBinarizer
sklearn.preprocessing.label_binarize=label.label_binarize
exec(compile(data["sklearn/naive_bayes.py"],n,"exec"),m.__dict__)
print(json.dumps(dict(host_sklearn=sklearn.__version__,host_scipy=scipy.__version__,
                       source="1.6.1",guest_count=0,**audit(evaluate(m.ComplementNB,FIX))),sort_keys=True))
