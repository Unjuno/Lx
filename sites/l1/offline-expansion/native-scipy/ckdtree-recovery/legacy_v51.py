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
