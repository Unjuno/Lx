"""Time-dependent QuTiP on LX: rotating field and sampled pulse."""
from cmath import exp
from hashlib import sha1
import json
from math import ceil, cos, isfinite, sin, sqrt
import sys

QOBJ = "a9f1e6cd40f0ccf696c4b1bfce31940f928ca4f5"
SESOLVE = "50e9f1f39ca49e7ec499d996234a95a8a5072c87"
OX, DZ, W = 0.83, 1.21, 0.71
TIMES = [0.0, 0.13, 0.49, 0.91, 1.37, 1.98, 2.71, 3.69, 4.85, 5.57]
KNOTS = [0.0, 0.19, 0.55, 1.30, 2.15, 2.80, 3.50]
PULSE_TIMES = [0.0, 0.12, 0.43, 0.95, 1.55, 2.38, 3.09, 3.50]
TOL = 2e-6
NAMES = ("x", "y", "z", "excited")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def field(t):
    """Actual analytic matrix of the rotating field."""
    off = OX * exp(-1j * W * t) / 2
    return ((DZ / 2, off), (off.conjugate(), -DZ / 2))


def pulse(t):
    return 0.25 + 0.50*t - 0.30*t*t + 0.10*t*t*t


def area(t):
    return 0.25*t + 0.25*t*t - 0.10*t*t*t + 0.025*t*t*t*t


def rotating_spinor(t):
    # H_lab = R H_0 R†, R = exp(-i W t Z / 2).
    # H_rot = (OX X + (DZ - W) Z) / 2.
    d = DZ-W
    w = sqrt(OX*OX+d*d)
    s = sin(w*t/2)
    return (exp(-.5j*W*t)*(cos(w*t/2)-1j*d*s/w),
            exp(.5j*W*t)*(-1j*OX*s/w))


def pulse_spinor(t):
    return cos(area(t)/2), -1j*sin(area(t)/2)


def expectations(state):
    a,b = state
    overlap = a.conjugate()*b
    return dict(x=2*overlap.real,y=2*overlap.imag,z=abs(a)**2-abs(b)**2,
                excited=abs(b)**2)


def mm(a,b):
    return tuple(tuple(sum(a[i][k]*b[k][j] for k in range(2)) for j in range(2))
                 for i in range(2))


def commutator(t):
    ab,ba=mm(field(0),field(t)),mm(field(t),field(0))
    return sqrt(sum(abs(ab[i][j]-ba[i][j])**2 for i in range(2) for j in range(2)))


def rk4_reference(matrix, grid):
    """Independent host oracle: iterate ψ'=-iH(t)ψ directly in the lab frame."""
    def rhs(t,y):
        h=matrix(t)
        return tuple(-1j*sum(v*w for v,w in zip(row,y)) for row in h)
    def add(y,k,h):
        return tuple(a+h*b for a,b in zip(y,k))
    y=(1+0j,0+0j)
    result=[y]
    for a,b in zip(grid,grid[1:]):
        n=ceil(512*(b-a))
        h=(b-a)/n
        for j in range(n):
            t=a+j*h
            k1=rhs(t,y)
            k2=rhs(t+h/2,add(y,k1,h/2))
            k3=rhs(t+h/2,add(y,k2,h/2))
            k4=rhs(t+h,add(y,k3,h))
            y=tuple(u+h*(p+2*q+2*r+s)/6 for u,p,q,r,s in zip(y,k1,k2,k3,k4))
        result.append(y)
    return result


def host_oracle():
    def pulse_h(t):
        a=pulse(t)/2
        return ((0.0,a),(a,0.0))
    errors={}
    finals={}
    for label,mat,ts,ref in (("rotating",field,TIMES,rotating_spinor),
                              ("sampled_cubic",pulse_h,PULSE_TIMES,pulse_spinor)):
        states=rk4_reference(mat,ts)
        errors[label]=max(abs(g-x) for t,y in zip(ts,states) for g,x in zip(y,ref(t)))
        finals[label]=expectations(ref(ts[-1]))
    c=commutator(TIMES[3])
    require(all(x<2e-11 for x in errors.values()) and c>.1, "independent oracle")
    return {"kind":"independent_host_oracle","native_qubit_executed":False,
            "rk4_vs_exact_spinor":errors,"final_expected":finals,"commutator_frobenius":c}


def git_blob(obj):
    spec=sys.modules[obj.__module__].__spec__
    raw=spec.loader.get_data(spec.origin)
    return sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()


def inspect_solver(r,times,ref,q):
    require(list(r.times)==times and tuple(r.e_data)==NAMES and len(r.states)==len(times),
            "named observables, time order or state history mismatch")
    require(r.stats["method"]=="scipy zvode adams","not the genuine Adams solver route")
    errors={name:0.0 for name in NAMES}
    state_error=norm_error=0.0
    for i,t in enumerate(times):
        state=r.states[i]
        require(isinstance(state,q.Qobj) and state.dims==[[2],[1]] and state.isket,
                "state history is not a QuTiP ket sequence")
        a=state.full()
        ket=(complex(a[0,0]),complex(a[1,0]))
        require(all(isfinite(z.real) and isfinite(z.imag) for z in ket),"nonfinite ket")
        exact=ref(t)
        state_error=max(state_error, *(abs(y-x) for y,x in zip(ket,exact)))
        norm_error=max(norm_error,abs(sum(abs(x)**2 for x in ket)-1))
        obsref=expectations(exact)
        for name,val in obsref.items():
            got=complex(r.e_data[name][i])
            require(isfinite(got.real) and isfinite(got.imag),"nonfinite observable")
            errors[name]=max(errors[name],abs(got-val))
    require(all(isfinite(x) and x<=TOL for x in [*errors.values(),state_error,norm_error]),
            f"observable/state error: {errors}, {state_error}, {norm_error}")
    return {"points":len(times),"observable_error":errors,"absolute_state_error":state_error,
            "norm2_error_without_normalization":norm_error,"method":r.stats["method"],
            "final":{name:float(complex(r.e_data[name][-1]).real) for name in NAMES}}


def native():
    require(sys.platform=="wasi","requires offline LX WASI")
    import numpy as np
    import qutip as q
    from scipy.integrate import _vode
    from scipy.interpolate import _dierckx

    require(q.__version__=="5.2.0" and q.Qobj.__module__=="qutip.core.qobj" and git_blob(q.Qobj)==QOBJ
            and q.sesolve.__module__=="qutip.solver.sesolve" and git_blob(q.sesolve)==SESOLVE,
            "unexpected QuTiP implementation")
    for name in (q.QobjEvo.__module__,_vode.__name__,_dierckx.__name__):
        require(sys.modules[name].__spec__.origin=="built-in","unexpected native provider: "+name)
    x,y,z=q.sigmax(),q.sigmay(),q.sigmaz()
    initial=q.basis(2,0)
    eops=dict(x=x,y=y,z=z,excited=q.basis(2,1).proj())
    opts={"method":"adams","atol":1e-10,"rtol":1e-8,"max_step":0.12,
          "normalize_output":False,"store_states":True,"progress_bar":""}

    def drive_x(t,w):
        return cos(w*t)

    def drive_y(t,w):
        return sin(w*t)

    def run_rotating():
        h=q.QobjEvo([.5*DZ*z,[.5*OX*x,drive_x],[.5*OX*y,drive_y]],args={"w":W},function_style="pythonic")
        t=TIMES[3]
        h0,ht=h(0),h(t)
        actual=float(np.linalg.norm((h0@ht-ht@h0).full()))
        expected=commutator(t)
        require(actual>.1 and abs(actual-expected)<1e-13,"noncommuting Hamiltonian")
        r=q.sesolve(h,initial,TIMES,e_ops=eops,options=opts)
        return dict(inspect_solver(r,TIMES,rotating_spinor,q),commutator_frobenius=actual)

    def run_sampled():
        coeff=q.coefficient(np.array([pulse(t) for t in KNOTS]),tlist=np.array(KNOTS),order=3)
        require(type(coeff).__name__=="InterCoefficient"
                and type(coeff).__module__=="qutip.core.cy.coefficient","not native spline coefficient")
        probes=[.11,.47,.92,1.63,2.37,3.19]
        err=max(abs(coeff(t)-pulse(t)) for t in probes)
        require(err<1e-12,"sampled spline semantics")
        h=q.QobjEvo([[.5*x,coeff]])
        r=q.sesolve(h,initial,PULSE_TIMES,e_ops=eops,options=opts)
        return dict(inspect_solver(r,PULSE_TIMES,pulse_spinor,q),interpolation_error=err,knot_count=len(KNOTS))

    for name,test in (("rotating",run_rotating),("sampled_cubic",run_sampled)):
        try:
            got={"kind":name,"status":"pass","metrics":test()}
        except Exception as error:
            got={"kind":name,"status":"fail","type":type(error).__name__,"message":str(error)[:400]}
        print(json.dumps(got,sort_keys=True,separators=(",",":")),flush=True)
    print(json.dumps({"kind":"provenance","qobj_git_blob":QOBJ,"sesolve_git_blob":SESOLVE,
                      "qutip_version":q.__version__,"vode":_vode.__name__,"scipy_spline":_dierckx.__name__},
                     sort_keys=True,separators=(",",":")),flush=True)


if __name__=="__main__":
    if sys.argv[1:]==["--oracle-only"]:
        print(json.dumps(host_oracle(),sort_keys=True,separators=(",",":")))
    else:
        native()
