# KMeans prediction on unseen points: archived WASI

Genuine scikit-learn 1.9.1 on the exact previously verified metered WASM and reviewed overlay. The distinct input trains fixed-init Lloyd on 12 points in 3 dimensions. On 11 disjoint inputs (including both sides of the cluster boundaries), every predicted label matches an exact rational nearest-center oracle. Centers `[[1,0,0],[11,1,2],[0,11,-2]]`, inertia 36, two iterations. The original four-point workload was not repeated.

The [receipt](kmeans-heldout-terminal.json) records one guest, exit 0, no stderr, 568,638,039/650M fuel, 21.795s and a 96 MiB declared cap. [Dataset](kmeans-heldout-data.json) and [independent oracle](exact-voronoi-oracle.json). This is not large-matrix, broad API, or hosted coverage.
