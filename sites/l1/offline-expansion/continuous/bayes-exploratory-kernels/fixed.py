"""One LX source-closure probe. Package loading is intentionally namespaced."""
import json
import sys

if __name__ == '__main__':
    sys.path.insert(0, '/work/project.zip' if sys.platform == 'wasi' else sys.argv[1])

import numpy as np
from lx_kernels import hdbscan, numpyro, pymc


def sample(seed, x, observed):
    rng = np.random.default_rng(seed)
    proposal = pymc.NormalProposal(0.5)

    def logp(v):
        return -0.5 * (v * v + sum((v - y) ** 2 for y in observed)
                       + (1 + len(observed)) * np.log(2 * np.pi))

    accepted = 0
    posterior = []
    for step in range(40):
        trial = x + proposal(rng)
        x, moved = pymc.metrop_select(logp(trial) - logp(x), trial, x, rng)
        if step >= 20:
            posterior.append(float(x))
            accepted += int(moved)
    return posterior, accepted, float(logp(0.0))


def bayes():
    a, b = (sample(seed, x, (0.2, 0.4)) for seed, x in [(12, -0.75), (13, 0.75)])
    y = np.asarray([a[0], b[0]])
    return {'chains': y.tolist(), 'accepted': [a[1], b[1]], 'logp0': a[2],
            'rhat': float(numpyro.gelman_rubin(y)),
            'split_rhat': float(numpyro.split_gelman_rubin(y)),
            'hpdi_80': numpyro.hpdi(y.ravel(), prob=0.8).tolist()}


def density():
    x = np.array([0., 1., 3., 7., 20., 22., 25., 34., 54., 57., 61., 68., 85.])
    labels = np.array([0] * 4 + [1] * 4 + [2] * 4 + [-1])
    distances = np.abs(x[:, None] - x[None, :])
    out = {}
    for raw in (False, True):
        total, parts = hdbscan.validity_index(distances, labels, metric='precomputed',
                                              d=1, per_cluster_scores=True, mst_raw_dist=raw)
        out['raw' if raw else 'core'] = [float(total), parts.tolist()]
    return out


def graph():
    from lx_kernels import umap
    x = np.array([0., 1., 3., 7., 12., 20.])[:, None]
    distances = np.abs(x - x.T)
    ix = np.argsort(distances, kind='stable')[:, :4].astype(np.int32)
    ds = np.take_along_axis(distances, ix, axis=1)
    graph, sigmas, rhos = umap.fuzzy_simplicial_set(
        x, 4, None, 'euclidean', knn_indices=ix, knn_dists=ds)
    return {'rho': rhos.tolist(), 'sigma': sigmas.tolist(), 'graph': graph.toarray().tolist()}


if __name__ == '__main__':
    for tag, function in [('bayes', bayes), ('density', density), ('umap', graph)]:
        print(json.dumps({tag: function()}, separators=(',', ':'), allow_nan=False), flush=True)
