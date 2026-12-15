"""One genuine fixed-init KMeans regression on the new 140-registration pair."""
import json
import sys

assert sys.platform=="wasi"
import numpy as np
import sklearn
from sklearn.cluster import KMeans, _k_means_lloyd

assert sklearn.__version__=="1.9.1" and KMeans.__module__=="sklearn.cluster._kmeans"
assert sklearn.__file__.replace("\\","/").endswith("/sklearn/__init__.pyc")
assert _k_means_lloyd.__spec__.origin=="built-in"
assert _k_means_lloyd.lloyd_iter_chunked_dense.__module__=="sklearn.cluster._k_means_lloyd"
print("LX_KMEANS_140_PHASE:public_and_native_ready",flush=True)
with open("/work/dataset.bin","rb") as f:
    data=json.load(f)
x=np.asarray(data["train"],dtype=np.float64)
init=np.asarray(data["initialization"],dtype=np.float64)
q=np.asarray(data["heldout"],dtype=np.float64)
assert (x.shape,init.shape,q.shape)==((12,2),(3,2),(12,2))
r=KMeans(n_clusters=3,init=init,n_init=1,random_state=11,algorithm="lloyd").fit(x)
print("LX_KMEANS_140_PHASE:fit_complete",flush=True)
pred=r.predict(q)
assert isinstance(r,KMeans) and r.algorithm=="lloyd"
assert r.cluster_centers_.dtype==np.float64 and r.cluster_centers_.shape==(3,2)
assert pred.dtype.kind=="i" and pred.shape==(12,)
print(json.dumps({
    "platform":sys.platform,"python":sys.version.split()[0],"sklearn":sklearn.__version__,
    "estimator_module":KMeans.__module__,"lloyd_origin":_k_means_lloyd.__spec__.origin,
    "centers":r.cluster_centers_.tolist(),"inertia":r.inertia_,"iterations":r.n_iter_,
    "predictions":pred.tolist(),"training_labels":r.labels_.tolist(),
},sort_keys=True,separators=(",",":"),allow_nan=False),flush=True)
