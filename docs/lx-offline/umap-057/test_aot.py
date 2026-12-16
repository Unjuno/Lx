"""Host A/B checks for the typed serial epoch; requires _umap_epoch extension."""
import json
import sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from extract_kernels import extract
from dense_profile import embed
from trust_check import trustworthiness
from scipy.sparse import coo_matrix
from _umap_epoch import epoch, rng_draw

root = Path(sys.argv[1])
kernels = {}
pins = json.loads((HERE / "umap-057-pins.json").read_bytes())
exec(compile(extract(root, pins), "upstream_serial", "exec"), kernels)
SEED = 11
rng = np.random.default_rng(SEED)
ref_draw = kernels["tau_rand_int"]
init = rng.integers(-(2**62), 2**62, size=(32, 3), dtype=np.int64)
init[:4] = [[0, 0, 0], [-1, -1, -1], [-(2**63), 1, 2**63-1], [123, 456, 789]]
state = init.copy()
for _ in range(24):
    for j in range(len(state)):
        assert rng_draw(state, j) == ref_draw(init[j])
    np.testing.assert_array_equal(state, init)


def wrap(compare):
    calls = 0

    def run(*args):
        nonlocal calls
        (z, tail_z, hi, ti, rows, eps, a, b, state, gamma, dim, move,
         alpha, pn, nn, np_, n, dens, *_rest) = args
        assert tail_z is z and gamma == 1 and dim == 2 and move and not dens
        if compare:
            # From the SAME state and coordinates, isolate each epoch's error;
            # differences cannot accumulate and change later draws.
            target, expected_state = z.copy(), state.copy()
            target_neg, target_pos = nn.copy(), np_.copy()
            controls = (target, target, hi, ti, rows, eps, a, b, expected_state, gamma,
                        dim, move, alpha, pn, target_neg, target_pos, n, dens, *_rest)
            kernels["_optimize_layout_euclidean_single_epoch"](*controls)
        epoch(z, hi.astype("int64", copy=False), ti.astype("int64", copy=False),
              eps, state, pn, nn, np_, n, a, b, alpha)
        if compare:
            np.testing.assert_array_equal(state, expected_state)
            np.testing.assert_array_equal(nn, target_neg)
            np.testing.assert_array_equal(np_, target_pos)
            np.testing.assert_allclose(z, target, rtol=2e-5, atol=2e-5)
        calls += 1
    return run, lambda: calls


rng = np.random.default_rng(SEED)
centers = np.array([[-7.,0.,0.,0.,0.,0.],[7.,0.,0.,0.,0.,0.],[0.,9.,0.,0.,0.,0.]])
x = np.repeat(centers, 32, axis=0) + rng.normal(0,.18,(96,6))
a,b = 1.7502249632754288, 0.8420553925106006
control, graph = embed(x, kernels, a, b)
# Compare graph union/threshold with the original sparse representation.
y = x.astype(np.float32).astype(np.float64)
dmat = np.sqrt(np.sum((y[:,None,:]-y[None,:,:])**2, axis=2))
idx = kernels["fast_knn_indices"](dmat, 10)
within = dmat[np.arange(len(x))[:,None],idx].astype(np.float32)
sig,rho = kernels["smooth_knn_dist"](within, 10.)
hi,ti,val,_ = kernels["compute_membership_strengths"](idx,within,sig,rho)
g = coo_matrix((val,(hi,ti)),shape=dmat.shape)
g.eliminate_zeros()
g = (g + g.T - g.multiply(g.T)).tocoo()
g.data[g.data < g.data.max()/80] = 0.
g.eliminate_zeros()
order = np.lexsort((g.col,g.row))
for a0,b0 in zip(graph,(g.row[order],g.col[order],g.data[order])):
    np.testing.assert_array_equal(a0,b0)

step,count = wrap(True)
trial,_ = embed(x, dict(kernels, _optimize_layout_euclidean_single_epoch=step), a,b)
assert count() == 80
trust = trustworthiness(x.tolist(),trial.tolist())
assert trust > .90
print(json.dumps(dict(epochs=count(),draws=32*24,edges=len(graph[0]),
    reference_trustworthiness=trustworthiness(x.tolist(),control.tolist()),
    candidate_trustworthiness=trust,guest_count=0,hosted=False)))
