"""Dense k-means with explicit initial centers and independent assignment."""
import json
import numpy as np
from scipy.cluster.vq import kmeans2, vq

pts = np.array([[-4., 0.], [-3., -1.], [-2., 1.], [2., 0.], [3., 1.], [4., -1.]])
init = np.array([[-4., 0.], [4., 0.]])
centers, labels = kmeans2(pts, init, iter=3, minit="matrix")
check, dist = vq(pts, centers)
sse = float(dist @ dist)
if (labels.tolist() != [0, 0, 0, 1, 1, 1] or check.tolist() != labels.tolist()
        or centers.tolist() != [[-3., 0.], [3., 0.]] or not abs(sse - 8.) <= 1e-10):
    raise ValueError("unexpected partition or error")
print(json.dumps(dict(centers=centers.tolist(), labels=labels.tolist(), sse=round(sse, 6)),
                 sort_keys=True, separators=(",", ":")))
