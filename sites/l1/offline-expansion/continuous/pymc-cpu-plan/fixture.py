"""Unexecuted genuine CPU sampling fixture. Configure PYTENSOR_FLAGS before imports."""
import json, math
from fractions import Fraction as Q
import numpy as np
import pymc as pm
from pytensor.compile.mode import Mode

def qlog(mu):
    return -(mu*mu + sum((y-mu)**2 for y in (Q(1,5),Q(2,5))))/2
assert (qlog(Q(1,5))-qlog(0),qlog(1)-qlog(0))==(Q(3,50),Q(-9,10))
assert pm.__version__=="5.22.0"
mode=Mode(linker="py",optimizer="fast_compile")
with pm.Model() as model:
    mu=pm.Normal("mu",0,1)
    pm.Normal("y",mu,1,observed=np.array([0.2,0.4],dtype=np.float64))
    logp=model.compile_logp(mode=mode)
    ell=lambda x: float(logp({"mu":np.asarray(x,dtype=np.float64)}))
    assert math.isclose(ell(0.2)-ell(0),0.06,abs_tol=1e-12)
    assert math.isclose(ell(1)-ell(0),-0.9,abs_tol=1e-12)
    step=pm.Metropolis(vars=[mu],compile_kwargs={"mode":mode})
    trace=pm.sample(2048,tune=512,chains=1,cores=1,blas_cores=None,nuts_sampler="pymc",
                    random_seed=7141,step=step,initvals={"mu":0.0},
                    progressbar=False,return_inferencedata=False,compute_convergence_checks=False)
    x=trace.get_values("mu")
assert x.shape==(2048,) and np.isfinite(x).all() and np.ptp(x)>0
print(json.dumps({"exact_mean":"1/5","exact_variance":"1/3",
                  "sample_mean":float(x.mean()),"sample_variance":float(x.var(ddof=1))}))
