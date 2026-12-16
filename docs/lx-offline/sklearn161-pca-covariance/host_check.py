from pathlib import Path
from types import ModuleType
import ast
from hashlib import sha256
from zipfile import ZipFile
import json
import sys
import numpy as np
import sklearn
from oracle import audit,FIXTURE
from pca_extract import patch
src=patch(Path(__file__).with_name("upstream"))
import sklearn.decomposition as decomp
import sklearn.utils._array_api as arr
# Host 1.8 support moved this unused helper. Preserve the exact pinned implementation.
if not hasattr(arr,"_fill_or_add_to_diagonal"):
    with ZipFile(sys.argv[1]) as z:
        support=z.read("sklearn/utils/_array_api.py")
    assert sha256(support).hexdigest()=="63e050b06bf5825b23024b8f4e9fa8382465b5b6519cc3aea0f7fa7329af1cc7"
    n=next(x for x in ast.parse(support).body if isinstance(x,ast.FunctionDef) and x.name=="_fill_or_add_to_diagonal")
    exec(compile(ast.Module(body=[n],type_ignores=[]),"<pinned LX helper>","exec"),arr.__dict__)
for n in ("_base","_pca"):
    key="sklearn.decomposition."+n
    m=ModuleType(key)
    m.__package__="sklearn.decomposition"
    exec(compile(src["sklearn/decomposition/"+n+".py"],key,"exec"),m.__dict__)
    sys.modules[key]=m
PCA=sys.modules["sklearn.decomposition._pca"].PCA
obj=FIXTURE
x=np.array(obj["train"],dtype=np.float64)
h=np.array(obj["holdout"],dtype=np.float64)
out={}
for whiten in (False,True):
    m=PCA(n_components=2,svd_solver="covariance_eigh",whiten=whiten)
    fit=m.fit_transform(x)
    test=m.transform(h)
    rec=m.inverse_transform(test)
    out[str(int(whiten))]=dict(
        fit=fit.tolist(),test=test.tolist(),rec=rec.tolist(),components=m.components_.tolist(),
        ratio=m.explained_variance_ratio_.tolist(),variance=m.explained_variance_.tolist(),
        noise=float(m.noise_variance_),singular=m.singular_values_.tolist(),mean=m.mean_.tolist(),
        solver=m._fit_svd_solver,samples=m.n_samples_)

print(json.dumps(dict(host_support_sklearn=sklearn.__version__,PCA_source="1.6.1",check=audit(out)),sort_keys=True))
