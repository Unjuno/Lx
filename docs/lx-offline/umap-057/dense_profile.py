"""Scope-only UMAP 0.5.7 dense Euclidean random-init pipeline."""
import numpy as np


def embed(x, kernels, a, b, seed=11, neighbors=10, epochs=80):
    x = np.ascontiguousarray(x, dtype=np.float32)
    if (x.ndim != 2 or not 8 <= len(x) <= 128 or not 1 <= x.shape[1] <= 8
            or not np.isfinite(x).all() or not 2 <= neighbors < len(x)
            or not 11 <= epochs <= 100 or not (a > 0 and b > 0)):
        raise ValueError("unsupported dense input")
    # Distance source is equivalent to the metric used by the small-data branch.
    dx = x.astype(np.float64)
    dmat = np.sqrt(np.sum((dx[:, None, :] - dx[None, :, :])**2, axis=2))
    if not np.isfinite(dmat).all() or np.min(dmat + np.eye(len(x))) <= 0:
        raise ValueError("finite distinct rows required")
    idx = kernels["fast_knn_indices"](dmat, neighbors)
    distances = dmat[np.arange(len(x))[:, None], idx].astype(np.float32)
    sigma, rho = kernels["smooth_knn_dist"](distances, float(neighbors))
    rows, cols, val, _ = kernels["compute_membership_strengths"](idx, distances, sigma, rho)
    # No repeated coordinates for distinct inputs. Default fuzzy union, row-major COO.
    graph = np.zeros(dmat.shape, dtype=np.float32)
    graph[rows, cols] = val
    graph = graph + graph.T - graph * graph.T
    graph[graph < graph.max() / float(epochs)] = 0.
    head, tail = np.nonzero(graph)
    eps = kernels["make_epochs_per_sample"](graph[head, tail], epochs)
    rng = np.random.RandomState(seed)
    z = rng.uniform(-10., 10., size=(len(x), 2)).astype(np.float32)
    state = rng.randint(np.iinfo(np.int32).min + 1, np.iinfo(np.int32).max - 1, 3).astype(np.int64)
    z = (10. * (z - np.min(z, axis=0)) / (np.max(z, axis=0) - np.min(z, axis=0))).astype(np.float32, order="C")
    state = np.full((len(z), 3), state, dtype=np.int64) + z[:, 0].astype(np.float64).view(np.int64).reshape(-1, 1)
    per_neg = eps / 5.
    next_positive, next_negative = eps.copy(), per_neg.copy()
    alpha = 1.
    step = kernels["_optimize_layout_euclidean_single_epoch"]
    for epoch in range(epochs):
        step(z, z, head, tail, len(z), eps, a, b, state, 1., 2, True, alpha,
             per_neg, next_negative, next_positive, epoch, False,
             None, None, 0., 0., 0., 0., None, None, 0.)
        alpha = 1. - float(epoch) / float(epochs)
    if not np.isfinite(z).all():
        raise ValueError("non-finite embedding")
    return z, (head, tail, graph[head, tail])
