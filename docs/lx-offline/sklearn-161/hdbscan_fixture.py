"""Generate the original 96-point, three-cloud clustering problem (NumPy 2.3.5)."""
import json
import numpy as np

rng = np.random.default_rng(8)
x = np.repeat(np.array([[-5., 0.], [5., 0.], [0., 7.]]), 32, axis=0)
x += rng.normal(0, .2, (96, 2))
print(json.dumps(dict(model="hdbscan", points=x.tolist(), truth=np.repeat(np.arange(3), 32).tolist(),
                      min_cluster_size=10, min_samples=4), sort_keys=True, separators=(",", ":")))
