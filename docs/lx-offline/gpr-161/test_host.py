"""Host preflight for pinned sklearn GPR source and independent oracle."""
import importlib.machinery
import json
import math
from pathlib import Path
import sys
import types
import numpy as np
import sklearn
from scipy.spatial.distance import cdist, pdist, squareform

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from gpr_extract import patch
from gpr_oracle import expected, X, Q, Y, NOISE

parts=patch(Path(sys.argv[1]))
package="sklearn.lx_gaussian_process"
mod=types.ModuleType(package)
mod.__path__=[]
mod.__package__=package
sys.modules[package]=mod
for key in ("_lx_sqeuclidean","kernels","_gpr"):
    name=package+"."+key
    source=parts["sklearn/gaussian_process/"+key+".py"]
    module=types.ModuleType(name)
    module.__file__="pinned_sklearn161/"+key+".py"
    module.__package__=package
    module.__spec__=importlib.machinery.ModuleSpec(name,loader=None)
    sys.modules[name]=module
    exec(compile(source,module.__file__,"exec"),module.__dict__)

gp=sys.modules[package+"._gpr"]
kern=sys.modules[package+".kernels"]
distance=sys.modules[package+"._lx_sqeuclidean"]
rng=np.random.default_rng(81)
a=rng.normal(size=(17,4))
b=rng.normal(size=(11,4))
np.testing.assert_allclose(distance.cdist(a,b,"sqeuclidean"),cdist(a,b,"sqeuclidean"),atol=1e-14)
np.testing.assert_allclose(distance.squareform(distance.pdist(a,"sqeuclidean")),
                           squareform(pdist(a,"sqeuclidean")),atol=1e-14)
x=np.array(X)[:,None]
q=np.array(Q)[:,None]
y=np.asarray(Y,dtype=float)
alpha=np.asarray(NOISE,dtype=float)
m=gp.GaussianProcessRegressor(kernel=kern.RBF(1/math.sqrt(2*math.log(2)),length_scale_bounds="fixed"),
                            alpha=alpha,optimizer=None,normalize_y=False).fit(x,y)
mean,cov=m.predict(q,return_cov=True)
mean2,std=m.predict(q,return_std=True)
want=expected()
results=dict(mean=mean.tolist(),cov=cov.tolist(),std=std.tolist(),
             lml=float(m.log_marginal_likelihood_value_))
errors={n:float(np.max(np.abs(np.asarray(v)-np.asarray(want[n])))) for n,v in results.items()}
assert max(errors.values())<=2e-12
np.testing.assert_array_equal(mean,mean2)
assert float(np.linalg.eigvalsh(cov).min())>-1e-14
print(json.dumps(dict(scope="host_pinned_gp_oracle",sklearn_support=sklearn.__version__,
                      upstream_estimator="1.6.1",guest_count=0,hosted=False,
                      distances_compared=323,errors=errors,det=want["det"],results=results)))
