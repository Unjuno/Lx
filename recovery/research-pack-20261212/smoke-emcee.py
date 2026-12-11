import json
import numpy as np
import emcee
np.random.seed(113)
rng=np.random.default_rng(113)
sampler=emcee.EnsembleSampler(6,2,lambda x: float(-0.5*np.dot(x,x)))
sampler.run_mcmc(rng.normal(size=(6,2)),8,progress=False)
chain=sampler.get_chain()
assert chain.shape==(8,6,2) and np.isfinite(chain).all()
print(json.dumps({'emcee':emcee.__version__,'chain':list(chain.shape)}))
