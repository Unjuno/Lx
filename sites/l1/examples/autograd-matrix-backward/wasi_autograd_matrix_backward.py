"""Fixed CPU tensor differentiation with Autograd; not a PyTorch runtime."""
import json
import sys
from importlib.metadata import version

import autograd
import autograd.numpy as np
from autograd import grad


def _matrix(x, dtype):
    if (not isinstance(x, np.ndarray) or x.shape != (2,2) or x.dtype.name != dtype
        or not np.isfinite(x).all() or (np.abs(x) > 10_000).any()):
        raise ValueError("expected a finite, bounded 2x2 " + dtype + " matrix")


def _squared_norm(x):
    return np.sum(x*x)


def _mixed_objective(x):
    det = x[0,0]*x[1,1] - x[0,1]*x[1,0]
    return det*det + _squared_norm(x)


def quadratic_backward(x):
    _matrix(x, "float32")
    g = grad(_squared_norm)(x)
    if g.shape != (2,2) or g.dtype.name != "float32" or not np.isfinite(g).all():
        raise ValueError("unexpected quadratic gradient")
    return {"shape":list(g.shape),"dtype":g.dtype.name,"loss":float(_squared_norm(x)),
            "gradient":g.tolist()}


def nonlinear_backward(x, v):
    _matrix(x, "float64")
    _matrix(v, "float64")
    gfun = grad(_mixed_objective)
    g = gfun(x)
    hv = grad(lambda m: np.sum(gfun(m)*v))(x)
    for r in (g,hv):
        if r.shape != (2,2) or r.dtype.name != "float64" or not np.isfinite(r).all():
            raise ValueError("unexpected mixed derivative")
    return {"shape":list(g.shape),"dtype":g.dtype.name,"loss":float(_mixed_objective(x)),
            "gradient":g.tolist(),"hvp":hv.tolist(),"directional":float(np.sum(g*v))}


def run_case():
    if version("autograd") != "1.9.1":
        raise RuntimeError("wrong Autograd version")
    if (sys.platform == "wasi" and
        autograd.__file__ != "/usr/local/lib/python315.zip/autograd/__init__.py"):
        raise RuntimeError("Autograd did not come from the bundled WASI archive")
    data = [[1.,2.],[3.,4.]]
    a = quadratic_backward(np.array(data,dtype=np.float32))
    b = nonlinear_backward(np.array(data,dtype=np.float64),
                            np.array([[1.,-2.],[.5,3.]],dtype=np.float64))
    return {"autograd":"1.9.1","scope":"matrix_backward_and_mixed_hvp","legacy":a,"mixed":b}


if __name__ == "__main__":
    print(json.dumps(run_case(),sort_keys=True,separators=(",",":"),allow_nan=False))
