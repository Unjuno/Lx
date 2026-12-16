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


# Independent scalar numeric profile: float32 coordinate differences and squared
# distance; coefficients and the sum before writing a float32 element are float64.
import ast as _ast
class Arithmetic(_ast.NodeTransformer):
    def visit_AugAssign(self, node):
        node=self.generic_visit(node)
        if isinstance(node.target, _ast.Subscript) and getattr(node.target.value,'id',None) in ('current','other'):
            source=_ast.parse("target[d] = float(target[d]) + 0",mode='exec').body[0]
            source.targets=[node.target]
            source.value.left.args[0].value=node.target.value
            source.value.right=node.value
            return source
        return node
    def visit_BinOp(self, node):
        node=self.generic_visit(node)
        if isinstance(node.op,_ast.Mult) and getattr(node.left,'id',None)=='grad_coeff':
            node.right=_ast.Call(func=_ast.Name(id='float',ctx=_ast.Load()),args=[node.right],keywords=[])
        return node
    def visit_Assign(self,node):
        node=self.generic_visit(node)
        if len(node.targets)==1 and getattr(node.targets[0],'id',None)=='dist_squared':
            node.value=_ast.Call(func=_ast.Name(id='float',ctx=_ast.Load()),args=[node.value],keywords=[])
        return node
fixed=_ast.parse(extract(root,pins))
f=next(n for n in fixed.body if isinstance(n,_ast.FunctionDef) and n.name=='_optimize_layout_euclidean_single_epoch')
typed_reference=dict(kernels)
exec(compile(_ast.fix_missing_locations(_ast.Module(body=[Arithmetic().visit(f)],type_ignores=[])),'typed_reference','exec'),typed_reference)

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
            typed_reference["_optimize_layout_euclidean_single_epoch"](*controls)
        epoch(z, np.ascontiguousarray(hi,dtype="int64"), np.ascontiguousarray(ti,dtype="int64"),
              eps, state, pn, nn, np_, n, a, b, alpha)
        if compare:
            np.testing.assert_array_equal(state, expected_state)
            np.testing.assert_array_equal(nn, target_neg)
            np.testing.assert_array_equal(np_, target_pos)
            np.testing.assert_array_equal(z, target)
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

from sklearn.cluster import HDBSCAN
from sklearn.metrics import adjusted_rand_score
labels=HDBSCAN(min_cluster_size=10,min_samples=5,algorithm='brute',n_jobs=1,copy=True).fit(trial).labels_
print(json.dumps(dict(cluster_control='sklearn_1.8.0', ari=adjusted_rand_score(np.repeat(np.arange(3),32),labels),n_clusters=len(set(labels)-{-1}),n_noise=int(np.sum(labels==-1)))))
assert len(set(labels)-{-1})==3 and adjusted_rand_score(np.repeat(np.arange(3),32),labels)>.95
