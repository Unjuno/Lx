import numpy as np
from scipy.spatial.distance import cdist, pdist
a = np.array([[0., 0.], [3., 4.]])
b = np.array([[0., 0.], [0., 4.], [3., 0.]])
cross = cdist(a, b, metric="euclidean")
within = pdist(b, metric="euclidean")
assert cross.shape == (2, 3) and np.allclose(cross, [[0., 4., 3.], [5., 3., 4.]], rtol=0, atol=1e-12)
assert within.shape == (3,) and np.allclose(within, [4., 3., 5.], rtol=0, atol=1e-12)
print({"scipy_distance": "euclidean", "cdist": cross.tolist(), "pdist": within.tolist()})
