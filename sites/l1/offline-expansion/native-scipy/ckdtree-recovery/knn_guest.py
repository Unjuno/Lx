import math
from scipy.spatial import cKDTree
tree = cKDTree([[0, 0], [2, 0], [0, 2], [2, 2]], leafsize=1)
distance, indices = tree.query([[1.8, 0.1], [0.1, 1.75]], k=2, workers=1)
assert tree.size > 1
assert indices.tolist() == [[1, 0], [2, 0]], indices
expected = [math.sqrt(.05), math.sqrt(3.25), math.sqrt(.0725), math.sqrt(3.0725)]
assert all(math.isclose(float(d), truth, rel_tol=1e-12)
           for d, truth in zip(distance.flat, expected)), distance
print({'scipy_spatial': 'cKDTree', 'indices': indices.tolist(),
       'distance': [[round(float(d), 6) for d in row] for row in distance]})

# Separate tie canaries. The unchanged historical query above is intentionally not replaced.
import _imp
import json
import scipy
from scipy.spatial import _ckdtree

TIE_CASES = (("center-k2", (1, 1), 2), ("center-k4", (1, 1), 4), ("edge-k2", (1, 0), 2))
assert scipy.__version__ == "1.18.1"
assert _imp.is_builtin("scipy.spatial._ckdtree") == 1
assert _ckdtree.__spec__.origin == "built-in" and cKDTree is _ckdtree.cKDTree

def row(key, count, d, ix):
    return {"id":key,"k":count,"indices":[int(v) for v in ix],
            "distances":[float(v) for v in d]}

rows = [row("legacy-"+str(i), 2, d, ix) for i,(d,ix) in enumerate(zip(distance,indices))]
for name,q,k in TIE_CASES:
    d,ix=tree.query(q,k=k,workers=1)
    rows.append(row(name,k,d,ix))
print(json.dumps({"backend":_ckdtree.__spec__.origin,"scipy":scipy.__version__,
                  "n":tree.n,"m":tree.m,"leafsize":tree.leafsize,"size":tree.size,
                  "workers":1,"rows":rows},allow_nan=False,sort_keys=True,separators=(",",":")))
