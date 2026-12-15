import hashlib
import json
import numpy as np
import scipy
from scipy.sparse import coo_array, issparse

assert scipy.__version__ == "1.18.1" and np.__version__ == "2.5.4"
with open("/work/dataset.bin", "rb") as file:
    payload = file.read(226)
digest = hashlib.sha256(payload).hexdigest()
assert len(payload) == 225
assert digest == "de613806cde54654267cdb15b405cb43646ffa6a63abb5d83b021740742b5749"
table = json.loads(payload)
assert sorted(table) == ["boundary_rejects", "dtype", "fills", "shape", "values", "version"]
assert table["shape"] == [2,9] and table["dtype"] == "float64"
assert table["version"] == "1.18.1" and table["boundary_rejects"] == 2
assert table["fills"] == [[-11.0,1.0,9.0,13.0], [17.0,2.0,-14.0,-19.0]]
values = np.array(table["values"],dtype=np.float64)
assert values.shape == (2,9) and np.isfinite(values).all()
# Exactly the ordered query coordinates exported by the fixed producer fixture.
q = np.array([-8.0,-6.0,-4.0,-2.0,0.0,3.0,4.0,8.0,12.0])
assert np.all(np.diff(q)>0.0)
interval = np.arange(q.size-1,dtype=np.int32)
ij = (np.repeat(interval,2),np.column_stack((interval,interval+1)).ravel())
weights = coo_array((np.repeat(np.diff(q)/2,2),ij),shape=(8,9)).tocsr()
assert issparse(weights) and weights.format == "csr" and weights.nnz == 16
areas = (weights@values.T).T
assert areas.shape == (2,8) and areas.dtype == np.float64
answer = {"input_sha256":digest,"input_bytes":len(payload),
          "input_shape":list(values.shape),"input_dtype":str(values.dtype),
          "query":q.tolist(),"operator_format":weights.format,
          "operator_shape":list(weights.shape),"operator_nnz":weights.nnz,
          "interval_areas":areas.tolist(),"total_areas":areas.sum(axis=1).tolist(),
          "scipy":scipy.__version__,"numpy":np.__version__}
print(json.dumps(answer,sort_keys=True,separators=(",",":")))

