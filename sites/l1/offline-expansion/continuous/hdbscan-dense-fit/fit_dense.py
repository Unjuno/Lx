# This interface is appended to the reviewed dense source closure by build.py.
def fit_dense(X, *, min_cluster_size=10, min_samples=4):
    """Dense, finite, Euclidean, exact single-linkage HDBSCAN; EOM selection.

    Return labels, membership strengths and cluster persistence. Input is
    bounded to 4..128 distinct observations in 1..8 dimensions. No missing
    values, approximate neighbour search, out-of-sample prediction or jobs.
    """
    X = np.asarray(X)
    if (X.ndim != 2 or X.dtype.kind not in "fiu" or not 4 <= len(X) <= 128
            or not 1 <= X.shape[1] <= 8):
        raise ValueError("expected a bounded real data matrix")
    if (type(min_cluster_size) is not int or type(min_samples) is not int
            or not 2 <= min_cluster_size <= len(X) or not 1 <= min_samples < len(X)):
        raise ValueError("invalid clustering size")
    X = X.astype(np.float64)
    if not np.isfinite(X).all() or np.max(np.abs(X)) > 1e6:
        raise ValueError("invalid finite range")
    delta = X[:, None, :] - X[None, :, :]
    distance = np.sqrt((delta * delta).sum(axis=2))
    if np.any(distance[~np.eye(len(X), dtype=bool)] < 1e-10):
        raise ValueError("observations must be separated")
    weighted = mutual_reachability(distance, min_samples)
    hierarchy = single_linkage(weighted)
    labels, probability, persistence, _, _ = _tree_to_labels(
        X, hierarchy, min_cluster_size=min_cluster_size)
    return labels, probability, persistence
