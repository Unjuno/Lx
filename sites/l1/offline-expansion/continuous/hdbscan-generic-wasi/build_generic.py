"""Build an LX-only narrow dispatch from P9's hash-checked source closure."""
import ast
from pathlib import Path

_ADAPTER = '''
from warnings import warn
from numpy import isclose

class Memory:
    def __init__(self, location, verbose=0):
        if location is not None:
            raise NotImplementedError("persistent cache is unsupported")
    def cache(self, fn):
        return fn

def issparse(x):
    return False  # entrypoint requires an exact numpy ndarray

def check_array(x, **kwargs):
    return x

def pairwise_distances(x, *, metric, **kwargs):
    if metric != "euclidean" or kwargs:
        raise NotImplementedError("only dense Euclidean distance is supported")
    d = x[:, None, :] - x[None, :, :]
    return np.sqrt((d*d).sum(axis=2))
'''

_GATE = '''
def hdbscan(X, min_cluster_size=5, min_samples=None, *,
            algorithm, metric, gen_min_span_tree=False):
    """Return the six upstream outputs for finite, distinct dense Euclidean rows."""
    if algorithm != "generic" or metric != "euclidean":
        raise NotImplementedError("explicit generic Euclidean dispatch required")
    if type(gen_min_span_tree) is not bool:
        raise TypeError("gen_min_span_tree must be a bool")
    if (type(X) is not np.ndarray or X.ndim != 2 or X.dtype.kind not in "fiu"
            or not 4 <= len(X) <= 128 or not 1 <= X.shape[1] <= 8):
        raise ValueError("expected a dense real ndarray of 4..128 by 1..8")
    X = X.astype(np.float64)
    if not np.isfinite(X).all() or np.max(np.abs(X)) > 1e6:
        raise ValueError("invalid finite range")
    distance = pairwise_distances(X, metric=metric)
    if np.any(distance[~np.eye(len(X), dtype=bool)] < 1e-10):
        raise ValueError("observations must be separated")
    return _upstream_hdbscan(X, min_cluster_size, min_samples,
                             algorithm=algorithm, metric=metric,
                             gen_min_span_tree=gen_min_span_tree)
'''

def build_generic(p9, upstream, out):
    src = p9.inputs(upstream)
    original = src["hdbscan/hdbscan_.py"]
    wanted = ("_hdbscan_generic", "hdbscan")
    defs = {node.name: ast.get_source_segment(original, node)
            for node in ast.parse(original).body
            if isinstance(node, ast.FunctionDef) and node.name in wanted}
    body = "\n\n".join([p9.module(src), _ADAPTER, defs[wanted[0]],
                         defs[wanted[1]].replace("def hdbscan(", "def _upstream_hdbscan(", 1),
                         _GATE])
    ast.parse(body)
    out.write_text(body, encoding="utf-8")

if __name__ == "__main__":
    import runpy
    import sys
    from types import SimpleNamespace
    p9, upstream, out = map(Path, sys.argv[1:])
    build_generic(SimpleNamespace(**runpy.run_path(str(p9))), upstream, out)
