"""Same fixed old LX case, using SciPy's distinct bounded vector quantization API."""
import json
import numpy as np
from scipy.cluster.vq import kmeans2,vq
X=np.array([[0.,0.],[0.,1.],[10.,10.],[10.,11.]],dtype=np.float64)
C0=np.array([[0.,0.],[10.,10.]],dtype=np.float64)
C,labels=kmeans2(X,C0,iter=2,minit='matrix',missing='raise')
final,distance=vq(X,C)
assert np.array_equal(labels,final) and np.array_equal(C,np.array([[0.,.5],[10.,10.5]]))
means=np.array([X[final==j].mean(axis=0) for j in range(2)])
assert np.array_equal(C,means)
inertia=float(distance@distance)
assert inertia==1.
print(json.dumps(dict(scope='scipy_vq_bounded_same_legacy_fixture',centers=C.tolist(),
  labels=final.tolist(),inertia=inertia,requested_lloyd_steps=2,fixed_point=True),
  sort_keys=True,separators=(',',':'),allow_nan=False))
