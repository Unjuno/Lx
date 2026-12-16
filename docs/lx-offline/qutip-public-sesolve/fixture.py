"""Exact LX legacy QuTiP example, plus a dense matrix oracle. No stand-in."""
import hashlib
import json
import math
import sys

GRAM_INPUT = [[1+2j, 2-1j], [3j, -2+1j]]
GRAM = [[14+0j, 3+1j], [3-1j, 10+0j]]
QOBJ = "a9f1e6cd40f0ccf696c4b1bfce31940f928ca4f5"
SESOLVE = "50e9f1f39ca49e7ec499d996234a95a8a5072c87"


def git_blob(obj):
    spec = sys.modules[obj.__module__].__spec__
    raw = spec.loader.get_data(spec.origin)
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()


def independent():
    assert [[sum(row[i].conjugate()*row[j] for row in GRAM_INPUT)
             for j in range(2)] for i in range(2)] == GRAM
    assert [math.cos(t) for t in (0,math.pi)] == [1,-1]
    return {"scope":"independent analytic oracle", "gram_trace":24, "expectation":[1,-1]}


def genuine():
    assert sys.platform=="wasi","requires WASI"
    import numpy as np
    import qutip as q
    from qutip.core.data import Dense
    from scipy.integrate import _vode
    from scipy.linalg import cython_blas

    assert q.__version__=="5.2.0"
    assert q.Qobj.__module__=="qutip.core.qobj" and git_blob(q.Qobj)==QOBJ
    assert q.sesolve.__module__=="qutip.solver.sesolve" and git_blob(q.sesolve)==SESOLVE
    for name in (Dense.__module__,q.QobjEvo.__module__,_vode.__name__,cython_blas.__name__):
        assert sys.modules[name].__spec__.origin=="built-in",name
    assert _vode.zvode is not None and "zcopy" in cython_blas.__pyx_capi__
    assert q.settings.idxint_size==32
    a = q.Qobj(GRAM_INPUT,dims=[[2],[2]],dtype="dense")
    assert type(a.data) is Dense
    r = a.dag() @ a
    assert r.full().tolist()==GRAM and r.tr()==24 and r.isherm and r.dims==[[2],[2]]
    h=.5*q.sigmax()
    legacy=q.sesolve(h,q.basis(2,0),[0.,np.pi],e_ops=[q.sigmaz()])
    exact=np.array(independent()["expectation"],dtype=float)
    got=np.asarray(legacy.expect[0]).real
    error=float(np.max(np.abs(got-exact)))
    assert np.allclose(got,exact,atol=1e-5,rtol=0)
    assert legacy.stats["method"]=="scipy zvode adams",legacy.stats
    limits=[0.,np.pi/4,np.pi/2,3*np.pi/4,np.pi]
    grid=q.sesolve(h,q.basis(2,0),limits,e_ops=[q.sigmaz()])
    errs=float(np.max(np.abs(np.asarray(grid.expect[0])-np.cos(limits))))
    assert errs <= 1e-5,(errs,grid.expect)
    # A distinct Hamiltonian and initial state exercise relative complex phase.
    init=(q.basis(2,0)+q.basis(2,1)).unit()
    rotated=q.sesolve(.5*q.sigmaz(),init,limits,e_ops=[q.sigmax(),q.sigmay()],
                      options={"store_states":True,"normalize_output":False,
                               "rtol":1e-7,"atol":1e-9})
    ref=np.array([[math.cos(t) for t in limits],[math.sin(t) for t in limits]])
    phase_error=float(np.max(np.abs(np.asarray(rotated.expect)-ref)))
    norm_error=max(abs(float(state.norm())-1) for state in rotated.states)
    assert phase_error<=1e-5 and norm_error<=1e-5,(phase_error,norm_error)
    return {"scope":"original QuTiP Qobj and exact LX legacy public sesolve",
            "phase_observable_error":phase_error,"phase_state_norm_error":norm_error,
            "gram_trace":24,"expectation":got.tolist(),"sesolve_error":error,"grid_error":errs,
            "method":legacy.stats["method"],"version":q.__version__,
            "idxint_bits":q.settings.idxint_size,"qobj_git_blob":git_blob(q.Qobj),
            "sesolve_git_blob":git_blob(q.sesolve)}


if __name__=="__main__":
    result = independent() if sys.argv[1:]==["--oracle-only"] else genuine()
    print(json.dumps(result,sort_keys=True,separators=(",",":")))
