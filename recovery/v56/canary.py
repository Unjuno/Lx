import numpy as np
from scipy.cluster.vq import kmeans2, vq
x = np.array([[0., 0.], [0., 2.], [10., 0.], [10., 2.]], dtype=np.float64)
initial = np.array([[0., 0.], [10., 0.]], dtype=np.float64)
center, labels = kmeans2(x, initial, iter=2, minit="matrix", missing="raise")
again, distance = vq(x, center)
assert center.tolist() == [[0., 1.], [10., 1.]], center
assert labels.tolist() == [0, 0, 1, 1] == again.tolist(), (labels, again)
assert distance.tolist() == [1., 1., 1., 1.], distance
print({"scipy_cluster": "kmeans2", "centers": center.tolist(), "labels": labels.tolist(), "distance": distance.tolist()})
