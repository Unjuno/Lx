"""Independent fixed-problem oracle. Default mode uses only the standard library."""
import hashlib
import json
import math
import statistics
import sys
from fractions import Fraction as F
from itertools import combinations, product
from pathlib import Path

HERE = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    result = dict(pairs)
    need(len(result) == len(pairs), 'duplicate JSON key')
    return result


def read(data):
    return json.loads(data, object_pairs_hook=unique)


def tape():
    # Standard normal/uniform variates only. No PyMC/NumPyro implementation.
    from numpy.random import default_rng
    streams = []
    for seed in (12, 13):
        rng = default_rng(seed)
        streams.append([[rng.standard_normal(), rng.random()] for _ in range(40)])
    return (json.dumps(streams, separators=(',', ':')) + '\n').encode('ascii')


def rhat(chains):
    size = len(chains[0])
    within = statistics.mean(map(statistics.variance, chains))
    between = statistics.variance(map(statistics.mean, chains))
    return math.sqrt(1.0 - 1.0 / size + between / within)


def posterior():
    # Standard normal prior; y=(0.2,0.4), unit noise. Completing the square
    # gives N(0.2,1/3). Compare ratios in probability, not log, space.
    data = (HERE / 'variates.json').read_bytes()
    need(digest(data) == '3e38e346efc7900f5b0778a5b6a2357da5514fa370895e20d3f00e88f12a0c8f', 'wrong random tape')
    draws = read(data)
    chains, counts = [], []
    for x, stream in zip((-0.75, 0.75), draws, strict=True):
        kept, moved = [], 0
        need(len(stream) == 40, 'bad stream length')
        for i, (z, u) in enumerate(stream):
            y = x + z / 2
            accept = u < math.exp(1.5 * ((x - .2) ** 2 - (y - .2) ** 2))
            if accept:
                x = y
            if i >= 20:
                kept.append(x)
                moved += int(accept)
        chains.append(kept)
        counts.append(moved)
    halves = [c[i:i+10] for c in chains for i in (0, 10)]
    xs = sorted(chains[0] + chains[1])
    # NumPyro 0.18 uses a gap floor(probability*n), first minimum on ties.
    i = min(range(8), key=lambda j: xs[j+32] - xs[j])
    return {'chains': chains, 'accepted': counts,
            'logp0': -1.5 * math.log(2 * math.pi) - 0.1,
            'rhat': rhat(chains), 'split_rhat': rhat(halves),
            'hpdi_80': [xs[i], xs[i+32]]}


def density(raw):
    # Exact rational oracle: enumerate all 20 three-edge subsets for each
    # four-vertex group; do not use the source's greedy spanning tree.
    groups = ((0, 1, 3, 7), (20, 22, 25, 34), (54, 57, 61, 68))
    core = {x: 0 if raw else 3 / sum(F(1, abs(x-y)) for y in g if y != x)
            for g in groups for x in g}

    def dist(x, y):
        return max(abs(x-y), core[x], core[y])

    inner, sparse = [], []
    for g in groups:
        viable = []
        for tree in combinations(combinations(g, 2), 3):
            # With four vertices, no isolated vertex implies connectedness
            # for a simple graph on exactly three edges.
            degree = {x: sum(x in edge for edge in tree) for x in g}
            if min(degree.values()) == 0:
                continue
            nodes = tuple(x for x in g if degree[x] > 1)
            inside = [e for e in tree if set(e) <= set(nodes)]
            viable.append((sum(dist(*e) for e in tree), nodes,
                           max(dist(*e) for e in (inside or tree))))
        need(len(viable) == 16, 'spanning tree count')
        best = min(v[0] for v in viable)
        answers = {(nodes, cost) for weight, nodes, cost in viable if weight == best}
        need(len(answers) == 1, 'ambiguous density tree')
        nodes, cost = answers.pop()
        inner.append(nodes)
        sparse.append(cost)
    scores = []
    for i, nodes in enumerate(inner):
        sep = min(dist(x, y) for j, other in enumerate(inner) if i != j
                  for x, y in product(nodes, other))
        scores.append((F(sep) - sparse[i]) / max(sep, sparse[i]))
    # One extra sample labelled -1 contributes no numerator mass.
    return [float(F(4, 13) * sum(scores)), list(map(float, scores))]


def graph():
    xs = (0, 1, 3, 7, 12, 20)
    w = [[0.] * 6 for _ in xs]
    rho, sigma = [], []
    for i, x in enumerate(xs):
        near = sorted((abs(x-y), j) for j, y in enumerate(xs) if i != j)[:3]
        r = near[0][0]
        # For k=4, one nonself membership is 1. Solve u^a + u^b = 1
        # for u=exp(-1/sigma), not a search directly in sigma.
        a, b = (distance - r for distance, _ in near[1:])
        lo, hi = 0., 1.
        for _ in range(60):
            mid = (lo + hi) / 2
            if mid**a + mid**b > 1:
                hi = mid
            else:
                lo = mid
        rho.append(r)
        sigma.append(-1 / math.log(mid))
        for distance, j in near:
            w[i][j] = mid ** (distance - r)
    return {'rho': rho, 'sigma': sigma, 'graph': [
        [1 - (1 - w[i][j]) * (1 - w[j][i]) for j in range(6)] for i in range(6)]}


def verify(stdout):
    records = [read(line) for line in stdout.splitlines()]
    targets = {'bayes': posterior(), 'density': {'raw': density(True), 'core': density(False)},
               'umap': graph()}
    need(len(records) == len(targets), 'wrong record count')
    errors = {}
    counts = {}

    def compare(got, want, key):
        if isinstance(want, dict):
            need(type(got) is dict and got.keys() == want.keys(), 'keys: ' + key)
            for k in want:
                compare(got[k], want[k], key + '.' + k if key else k)
        elif isinstance(want, list):
            need(type(got) is list and len(got) == len(want), 'shape: ' + key)
            for x, y in zip(got, want):
                compare(x, y, key)
        else:
            need(type(got) in (float, int) and math.isfinite(got), 'numeric: ' + key)
            tol = {'umap.sigma': 3e-4, 'umap.graph': 2e-5,
                   'umap.rho': 0., 'bayes.accepted': 0.}.get(key, 1e-11)
            err = abs(got - want)
            need(err <= tol, f'{key} error {err} exceeds {tol}')
            errors[key] = max(errors.get(key, 0.), err)
            counts[key] = counts.get(key, 0) + 1

    for record, key in zip(records, targets):
        compare(record, {key: targets[key]}, '')
    return {'scalars': sum(counts.values()), 'max_abs_error': errors}


def saved(file):
    rec = read(file.read_bytes())
    pins = {'scope': 'local_wasi_pair_A_source_kernels_only',
            'wasm_sha256': '03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652',
            'stdlib_sha256': 'b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1',
            'loader_sha256': 'a457750026b2f1e8cad2ab8f707895e7ea2d267415ec9066a1b9dea940a1bb83',
            'project_sha256': '9f48176cd38ca2a4dc253eb13ee35706da30571b7b1c4d1d6595c255af82db8b',
            'project_bytes': 66415, 'fuel_cap': 650000000,
            'fixed_sha256': digest((HERE / 'fixed.py').read_bytes()),
            'runner_sha256': digest((HERE / 'run.mjs').read_bytes())}
    need(all(rec[k] == v for k, v in pins.items()), 'wrong runtime or source identity')
    need(rec['hosted'] is False and rec['fresh_guest_count'] == 1, 'wrong scope')
    result = rec['result']
    need(result['exit_code'] == 0 and not result['stderr'] and result['termination'] is None
         and 0 < result['fuel_used'] <= rec['fuel_cap'], 'not a clean guest')
    raw = result['stdout'].encode()
    need((len(raw), digest(raw)) == (rec['stdout_bytes'], rec['stdout_sha256']), 'bad output')
    return verify(result['stdout'])


if __name__ == '__main__':
    if sys.argv[1:] == ['--variate-check']:
        need(tape() == (HERE / 'variates.json').read_bytes(), 'variates differ')
        print('host generated matching variates')
    elif sys.argv[1:] == ['--host']:
        print(json.dumps(verify(sys.stdin.read()), indent=2))
    else:
        print(json.dumps(saved(Path(sys.argv[1]) if len(sys.argv)>1 else HERE / 'terminal.json'),
                         indent=2))
