"""Non-convex cluster control: one ring around a compact group and four outliers."""
import json
import numpy as np

rng = np.random.default_rng(19)
a = np.linspace(0, 2*np.pi, 42, endpoint=False) + rng.normal(0, .01, 42)
r = rng.normal(5, .1, 42)
x = np.vstack([rng.normal(0, .35, (22, 2)), np.column_stack((r*np.cos(a), r*np.sin(a))),
               [[24., 18.], [-27., 16.], [-28., -19.], [24., -24.]]])
truth = np.array([0]*22 + [1]*42 + [-1]*4)
order = rng.permutation(len(x))
print(json.dumps(dict(model="hdbscan", points=x[order].tolist(), truth=truth[order].tolist(),
                      min_cluster_size=16, min_samples=4), sort_keys=True, separators=(",", ":")))
