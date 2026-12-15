"""New 3-D SciPy cKDTree workload; not the interrupted v51 workload."""
import _imp
import json
import scipy
from scipy.spatial import _ckdtree, cKDTree

POINTS = ((0,0,0),(2,0,0),(0,2,0),(0,0,2),(2,2,2),(-2,-2,0),(3,0,1))
QUERIES = (("unique-k3",(.5,.25,-.5),3),("tie-k3",(.5,.5,.5),3),("tie-k4",(.5,.5,.5),4))
assert scipy.__version__ == "1.18.1"
assert _imp.is_builtin("scipy.spatial._ckdtree") == 1
assert _ckdtree.__spec__.origin == "built-in" and cKDTree is _ckdtree.cKDTree
tree = cKDTree(POINTS, leafsize=2)
assert tree.size > 1
rows=[]
for label,point,k in QUERIES:
    distance,ids=tree.query(point,k=k,p=2.0,eps=0.0,workers=1)
    rows.append({"id":label,"k":k,"indices":[int(i) for i in ids],"distances":[float(d) for d in distance]})
print(json.dumps({"backend":_ckdtree.__spec__.origin,"scipy":scipy.__version__,"n":tree.n,"m":tree.m,
  "leafsize":tree.leafsize,"tree_size":tree.size,"p":2.0,"eps":0.0,"workers":1,"rows":rows},
  allow_nan=False,sort_keys=True,separators=(",",":")))
