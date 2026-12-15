"""Independent host reference and tests for the bounded dense port."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import sklearn
from sklearn.cluster import HDBSCAN
from sklearn.metrics import adjusted_rand_score

HERE = Path(__file__).resolve().parent


def problem(seed, with_noise):
    stream = np.random.default_rng(seed)
    target = np.arange(96) // 32
    X = np.array([(-5., 0.), (5., 0.), (0., 7.)])[target] + stream.normal(0, 0.2, size=(96, 2))
    if with_noise:
        X = np.concatenate((X, [[100., 100.], [-100., 50.], [25., -80.]]))
        perm = stream.permutation(99)
        X = X[perm]
        target = np.concatenate((target, [-1, -1, -1]))[perm]
    return X, target


def reference(seed, with_noise):
    X, target = problem(seed, with_noise)
    # sklearn counts the observation itself, unlike scikit-learn-contrib.
    actual = HDBSCAN(min_cluster_size=10, min_samples=5, algorithm='brute',
                     n_jobs=1, copy=True).fit(X)
    if (adjusted_rand_score(target, actual.labels_) != 1. or
            not np.array_equal(actual.labels_ == -1, target == -1)):
        raise ValueError('reference disagrees with ground truth')
    return {'seed': seed, 'shape': list(X.shape),
            'input_sha256': hashlib.sha256(X.astype('<f8').tobytes()).hexdigest(),
            'labels': actual.labels_.tolist(), 'probability': actual.probabilities_.tolist()}


def reference_text():
    obj = {'sklearn': sklearn.__version__, 'numpy': np.__version__,
           'legacy': reference(8, False), 'shuffled_noise': reference(13, True)}
    return json.dumps(obj, separators=(',', ':'), allow_nan=False) + '\n'


def regress(project):
    sys.path.insert(0, str(project))
    from lx_dense import fit_dense
    max_error = 0.
    for seed in range(16):
        answer = reference(seed, True)
        X, _ = problem(seed, True)
        labels, prob, _ = fit_dense(X, min_cluster_size=10, min_samples=4)
        error = float(np.max(np.abs(prob - answer['probability'])))
        agreement = adjusted_rand_score(labels, answer['labels'])
        if (not np.isfinite(error) or error > 1e-9 or agreement != 1 or
                not np.array_equal(labels == -1, np.asarray(answer['labels']) == -1)):
            raise ValueError(f'seed {seed} failed')
        max_error = max(max_error, error)
    xs = np.arange(24).reshape(12, 2)
    invalid = [(np.zeros((12, 2)), {}), (np.array([0, 1, 2, 3]), {}),
               (np.zeros((129, 2)), {}), (np.zeros((8, 9)), {}),
               (np.array([[0.], [1.], [2.], [float('nan')]]), {'min_cluster_size': 2, 'min_samples': 2}),
               (np.array([[0.], [1.], [2.], [1e7]]), {'min_cluster_size': 2, 'min_samples': 2}),
               (xs, {'min_cluster_size': 1}), (xs, {'min_samples': 12}),
               (xs, {'min_samples': True}), (xs, {'min_samples': 3.5}),
               (xs, {'min_cluster_size': 13}), (xs.astype(complex), {})]
    for case, kwargs in invalid:
        try:
            fit_dense(case, **kwargs)
        except ValueError:
            continue
        raise ValueError('invalid input was not refused')
    print(json.dumps({'host_noise_cases': 16, 'max_probability_error': max_error,
                      'invalid_refused': len(invalid)}))


if __name__ == '__main__':
    if len(sys.argv) == 1:
        print(reference_text(), end='')
    else:
        regress(Path(sys.argv[1]))
