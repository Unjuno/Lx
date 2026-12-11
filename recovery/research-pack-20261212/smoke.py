import json
import numpy as np
import emcee, patsy, lark
np.random.seed(113)
rng=np.random.default_rng(113)
sampler=emcee.EnsembleSampler(6,2,lambda x: float(-0.5*np.dot(x,x)))
sampler.run_mcmc(rng.normal(size=(6,2)),8,progress=False)
chain=sampler.get_chain()
assert chain.shape==(8,6,2) and np.isfinite(chain).all()
m=patsy.dmatrix("1 + x * C(group)",{"x":[1.,2.,3.,4.],"group":["a","b","a","b"]})
assert m.shape==(4,4) and np.allclose(m, [[1,0,1,0],[1,1,2,2],[1,0,3,0],[1,1,4,4]])
p=lark.Lark('start: INT "+" INT\nINT: /[0-9]+/\n%ignore /[ ]+/', parser="lalr",cache=False)
vals=[int(t) for t in p.parse("19 + 23").children]
assert sum(vals)==42
print(json.dumps({"packages":{"emcee":emcee.__version__,"patsy":patsy.__version__,"lark":lark.__version__},"mcmc_chain_shape":list(chain.shape),"design_matrix_shape":list(m.shape),"parsed_sum":sum(vals)}))
