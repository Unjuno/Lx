import json, numpy as np, cmaes
from cmaes import CMA
assert cmaes.__version__=="0.13.1"
start=np.array([3.,-3.]); target=np.array([.25,-.5])
c=CMA(mean=start.copy(),sigma=1.0,seed=42,population_size=8)
best=float("inf"); evaluations=0
for _ in range(16):
    batch=[c.ask() for _ in range(8)]
    rows=[(x,float(np.sum((x-target)**2))) for x in batch]
    assert all(np.isfinite(v) for _,v in rows)
    best=min(best,min(v for _,v in rows))
    evaluations+=len(rows)
    c.tell(rows)
assert evaluations==128 and best<1.38125
print(json.dumps({"version":cmaes.__version__,"evals":evaluations,"best":best},allow_nan=False,separators=(",",":")))
