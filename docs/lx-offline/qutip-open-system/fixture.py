"""Original QuTiP mesolve: two dissipative qubit workloads on offline LX."""
from cmath import exp
from hashlib import sha1
import json
from math import ceil, isfinite, sqrt
import sys

QOBJ = "a9f1e6cd40f0ccf696c4b1bfce31940f928ca4f5"
MESOLVE = "ad24b095e6f7139b026a4d7c7df8bb42d7dc5a14"
SESOLVE = "50e9f1f39ca49e7ec499d996234a95a8a5072c87"
SUPER = "706c2826b72aaf7a837d9359cd8abe8075471d04"
P, PHASE, W, GAMMA, DEPHASE = .65, .41, .93, .60, .17
DOWN, UP = .82, .21
DECAY_TIMES = [0.,.11,.37,.79,1.30,2.05,3.17,4.71]
THERMAL_TIMES = [0.,.19,.63,1.19,2.40,4.,7.,11.]
NAMES = ("ground","excited","x","y","z")
MATRIX_TOL = 2e-6
INVARIANT_TOL = 2e-8


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def decay(t):
    pop=P*exp(-GAMMA*t).real
    coh=sqrt((1-P)*P)*exp(-1j*PHASE)*exp((-.5*GAMMA-DEPHASE+1j*W)*t)
    return ((1-pop,coh),(coh.conjugate(),pop))


def thermal(t):
    stationary=UP/(DOWN+UP)
    pop=stationary+(1-stationary)*exp(-(UP+DOWN)*t).real
    return ((1-pop,0j),(0j,pop))


def targets(a):
    ground=a[0][0].real
    excited=a[1][1].real
    b=a[0][1]
    return dict(ground=ground,excited=excited,x=2*b.real,y=-2*b.imag,z=ground-excited)


def eigenvalues(a):
    x,y=a[0][0].real,a[1][1].real
    d=sqrt((x-y)**2+4*abs(a[0][1])**2)
    return (x+y-d)/2,(x+y+d)/2


def mm(a,b):
    return tuple(tuple(a[i][0]*b[0][j]+a[i][1]*b[1][j] for j in range(2)) for i in range(2))


def adj(a):
    return tuple(tuple(a[j][i].conjugate() for j in range(2)) for i in range(2))


def add(a,b,k):
    return tuple(tuple(a[i][j]+k*b[i][j] for j in range(2)) for i in range(2))


def rk4(matrix,jumps,grid,y):
    """Independent lab-frame RK4: integrate the matrix Lindblad equation."""
    collapse=[(c,adj(c),mm(adj(c),c)) for c in jumps]
    def rhs(a):
        l,r=mm(matrix,a),mm(a,matrix)
        result=tuple(tuple(-1j*(l[i][j]-r[i][j]) for j in range(2)) for i in range(2))
        for c,cd,dc in collapse:
            result=add(result,mm(mm(c,a),cd),1.)
            result=add(result,mm(dc,a),-.5)
            result=add(result,mm(a,dc),-.5)
        return result
    states=[y]
    for a,b in zip(grid,grid[1:]):
        count=ceil((b-a)*512)
        h=(b-a)/count
        for _ in range(count):
            a1=rhs(y)
            a2=rhs(add(y,a1,h/2))
            a3=rhs(add(y,a2,h/2))
            a4=rhs(add(y,a3,h))
            y=add(y,add(add(add(a1,a2,2),a3,2),a4,1),h/6)
        states.append(y)
    return states


def host_oracle():
    h=((-W/2,0j),(0j,W/2))
    ldown=lambda g:((0j,sqrt(g)),(0j,0j))
    lu=((0j,0j),(sqrt(UP),0j))
    lp=((sqrt(DEPHASE/2),0j),(0j,-sqrt(DEPHASE/2)))
    error,final={},{}
    for key,ref,ts,j in (("damping_dephasing",decay,DECAY_TIMES,(ldown(GAMMA),lp)),
                          ("thermal_balance",thermal,THERMAL_TIMES,(ldown(DOWN),lu))):
        states=rk4(h,j,ts,ref(0.))
        error[key]=max(abs(a[i][k]-ref(t)[i][k]) for t,a in zip(ts,states)
                       for i in range(2) for k in range(2))
        final[key]=targets(ref(ts[-1]))
    require(all(e<5e-11 for e in error.values()),f"independent integration did not confirm analytic solution: {error}")
    return {"kind":"independent_host_lindblad_oracle","native_mesolve_executed":False,
            "rk4_vs_exact_density":error,"final_expected":final,
            "stationary_excited_population":UP/(DOWN+UP)}


def git_blob(obj):
    spec=sys.modules[obj.__module__].__spec__
    raw=spec.loader.get_data(spec.origin)
    return sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()


def measure(r,times,ref,q,np):
    require(r.stats["solver"]=="Master Equation Evolution" and r.stats["method"]=="scipy zvode adams"
            and r.stats["num_collapse"]==2,"wrong solver/backend or collapse operators")
    require(list(r.times)==times and tuple(r.e_data)==NAMES and len(r.states)==len(times),
            "wrong density history or observable names")
    err={name:0. for name in NAMES}
    mat_err=trace_err=herm_err=eig_err=0.
    min_eig=1.
    min_after_0=1.
    for i,t in enumerate(times):
        rho=r.states[i]
        require(isinstance(rho,q.Qobj) and rho.isoper and rho.dims==[[2],[2]],"not a QuTiP density operator")
        a=rho.full()
        want=np.array(ref(t))
        require(np.isfinite(a).all(),"nonfinite density")
        mat_err=max(mat_err,float(np.max(np.abs(a-want))))
        trace_err=max(trace_err,abs(complex(np.trace(a))-1))
        herm_err=max(herm_err,float(np.max(np.abs(a-a.conj().T))))
        # Raw density matrices, never clipped or renormalized.
        evals=np.linalg.eigvalsh(a)
        require(np.isfinite(evals).all() and abs(evals[0]-eigenvalues(a)[0])<1e-12,
                "inconsistent eigenvalue check")
        min_eig=min(min_eig,float(evals[0]))
        if i:
            min_after_0=min(min_after_0,float(evals[0]))
        eig_err=max(eig_err,float(np.max(np.abs(evals-np.array(eigenvalues(want))))))
        for name,expected in targets(want).items():
            val=complex(r.e_data[name][i])
            require(isfinite(val.real) and isfinite(val.imag),"nonfinite observable")
            err[name]=max(err[name],abs(val-expected))
    require(min_eig>=-INVARIANT_TOL and min_after_0>0.,("positivity",min_eig,min_after_0))
    require(trace_err<=INVARIANT_TOL and herm_err<=INVARIANT_TOL,("trace/hermiticity",trace_err,herm_err))
    require(max(mat_err,eig_err,*err.values())<=MATRIX_TOL,("analytic mismatch",mat_err,eig_err,err))
    return {"points":len(times),"method":r.stats["method"],"num_collapse":r.stats["num_collapse"],
            "trace_error":trace_err,"hermiticity_error":herm_err,"matrix_error":mat_err,
            "eigenvalue_error":eig_err,"min_eigenvalue":min_eig,"min_eigenvalue_after_initial":min_after_0,
            "observable_error":err,"final":{name:float(complex(r.e_data[name][-1]).real) for name in NAMES}}


def native():
    require(sys.platform=="wasi","requires offline LX WASI")
    import numpy as np
    import qutip as q
    from scipy.integrate import _vode
    require(q.__version__=="5.2.0", "unexpected QuTiP version")
    require(q.mesolve.__module__=="qutip.solver.mesolve" and git_blob(q.mesolve)==MESOLVE
            and q.sesolve.__module__=="qutip.solver.sesolve" and git_blob(q.sesolve)==SESOLVE
            and q.Qobj.__module__=="qutip.core.qobj" and git_blob(q.Qobj)==QOBJ
            and q.liouvillian.__module__=="qutip.core.superoperator" and git_blob(q.liouvillian)==SUPER,
            "genuine QuTiP sources not used")
    require(_vode.__spec__.origin=="built-in" and _vode.zvode is not None,"missing native ZVODE")
    k0,k1=q.basis(2,0),q.basis(2,1)
    jump=k0 @ k1.dag()
    z=q.sigmaz()
    h=-.5*W*z
    initial=q.ket2dm(sqrt(1-P)*k0+exp(1j*PHASE)*sqrt(P)*k1)
    eops=dict(ground=k0.proj(),excited=k1.proj(),x=q.sigmax(),y=q.sigmay(),z=z)
    opt={"method":"adams","atol":1e-11,"rtol":1e-9,"max_step":.13,
         "normalize_output":False,"store_states":True,"progress_bar":""}
    workloads=(
        ("damping_dephasing", initial, DECAY_TIMES, [sqrt(GAMMA)*jump,sqrt(DEPHASE/2)*z], decay),
        ("thermal_balance", k1.proj(), THERMAL_TIMES, [sqrt(DOWN)*jump,sqrt(UP)*jump.dag()], thermal),
    )
    for name,rho,ts,c,ref in workloads:
        try:
            r=q.mesolve(h,rho,ts,c_ops=c,e_ops=eops,options=opt)
            row={"kind":name,"status":"pass","metrics":measure(r,ts,ref,q,np)}
        except Exception as err:
            row={"kind":name,"status":"fail","type":type(err).__name__,"message":str(err)[:400]}
        print(json.dumps(row,sort_keys=True,separators=(",",":")),flush=True)
    # A distinct, short closed-system case checks the sesolve export survived.
    plus=(k0+k1).unit()
    closed=q.sesolve(.23*z,plus,[0.,.7],e_ops=[q.sigmax(),q.sigmay()],options=opt)
    axis=.46*.7
    expected=(exp(1j*axis).real, exp(1j*axis).imag)
    closed_err=max(abs(complex(x[-1])-v) for x,v in zip(closed.expect,expected))
    require(closed.stats["method"]=="scipy zvode adams" and isfinite(closed_err)
            and closed_err<=MATRIX_TOL,"closed-system regression")
    print(json.dumps({"kind":"provenance","qutip_version":q.__version__,"qobj_git_blob":QOBJ,
                      "sesolve_git_blob":SESOLVE,"closed_regression_error":closed_err,
                      "mesolve_git_blob":MESOLVE,"superoperator_git_blob":SUPER,
                      "vode":_vode.__name__},sort_keys=True,separators=(",",":")),flush=True)


if __name__=="__main__":
    if sys.argv[1:]==["--oracle-only"]:
        print(json.dumps(host_oracle(),sort_keys=True,separators=(",",":")))
    else:
        native()
