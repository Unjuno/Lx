"""Historical hdbscan input and a separate shuffled/outlier control."""
import hashlib
import json
import sys

sys.path.insert(0, '/work/project.zip' if sys.platform == 'wasi' else sys.argv[1])

import numpy as np
from lx_dense import fit_dense


def compute(seed, control):
    rng = np.random.default_rng(seed)
    X = np.repeat(np.array([[-5., 0.], [5., 0.], [0., 7.]]), 32, axis=0)
    X += rng.normal(0, .2, (96, 2))
    if control:
        X = np.vstack([X, [[100., 100.], [-100., 50.], [25., -80.]]])
        X = X[rng.permutation(len(X))]
    labels, probability, persistence = fit_dense(X, min_cluster_size=10, min_samples=4)
    return {'seed': seed, 'shape': list(X.shape), 'labels': labels.tolist(),
            'input_sha256': hashlib.sha256(X.astype('<f8').tobytes()).hexdigest(),
            'probability': [round(float(p), 10) for p in probability] if not control else None,
            'probability_sum': float(probability.sum()),
            'persistence': persistence.tolist()}


print(json.dumps({'legacy': compute(8, False), 'shuffled_noise': compute(13, True)},
                 allow_nan=False, separators=(',', ':')))
