"""Host-only evidence. Run with the pinned UMAP checkout as argv[1]."""
import ast
import json
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_kernels import extract
from dense_profile import embed
from trust_check import trustworthiness
root = Path(sys.argv[1])
pins = json.loads(Path(__file__).with_name("umap-057-pins.json").read_bytes())
kernels = {}
exec(compile(extract(root, pins), "upstream_serial", "exec"), kernels)
from scipy.optimize import curve_fit
from sklearn.cluster import HDBSCAN
from sklearn.metrics import adjusted_rand_score
from sklearn.manifold import trustworthiness as original
rng=np.random.default_rng(11)
truth=np.repeat(np.arange(3),32)
centers=np.array([[-7.,0.,0.,0.,0.,0.],[7.,0.,0.,0.,0.,0.],[0.,9.,0.,0.,0.,0.]])
X=np.repeat(centers,32,axis=0)+rng.normal(0,.18,(96,6))
fit={"np":np,"curve_fit":curve_fit}
node = next(n for n in ast.parse((root / "umap/umap_.py").read_bytes()).body
            if isinstance(n, ast.FunctionDef) and n.name == "find_ab_params")
exec(compile(ast.Module(body=[node], type_ignores=[]), "upstream_curve_fit", "exec"), fit)
a,b=fit["find_ab_params"](1.,.05)
z,graph=embed(X,kernels,a,b)
tw=trustworthiness(X.tolist(),z.tolist())
delta=abs(tw-original(X,z,n_neighbors=5))
cl=HDBSCAN(min_cluster_size=10,min_samples=5,algorithm="brute",n_jobs=1,copy=True).fit(z)
print(json.dumps(dict(scope="host_kernel_prototype",shape=list(z.shape),a=a,b=b,trustworthiness=tw,reference_error=delta,edges=len(graph[0]),ari=adjusted_rand_score(cl.labels_,truth),clusters=len(set(cl.labels_)-{-1}),noise=int((cl.labels_==-1).sum()))))
assert tw > .9 and delta < 1e-12 and adjusted_rand_score(cl.labels_,truth)>.95
