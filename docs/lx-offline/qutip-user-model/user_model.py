"""Data-only small-system QuTiP profile. LX launches entry('/work/model.json')."""
from hashlib import sha256
import json
from math import isfinite
import re

MAX_INPUT = 8192
MAX_OUTPUT = 3900
MODEL_FORMAT = "lx-qutip-model-v1"
RESULT_FORMAT = "lx-qutip-result-v1"
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,31}", re.ASCII)
HERM_TOL = 1e-12
INITIAL_TOL = 1e-10
RESULT_TOL = 2e-8

class ModelError(ValueError):
    """Safe, machine-readable contract violation."""

def check(condition, code):
    if not condition:
        raise ModelError(code)

def keys(obj, required, optional=()):
    check(type(obj) is dict and set(required) <= obj.keys()
          and obj.keys() <= set(required) | set(optional), "unexpected_fields")

def sequence(xs, low, high, code):
    check(type(xs) is list and low <= len(xs) <= high, code)
    return xs

def real(x, cap):
    check(type(x) in (float,int) and -cap <= x <= cap, "invalid_number")
    return float(x)

def scalar(x):
    if type(x) is list:
        sequence(x, 2, 2, "invalid_complex")
        v = complex(real(x[0],4),real(x[1],4))
    else:
        v = complex(real(x,4))
    check(abs(v)<=4, "matrix_entry_too_large")
    return v

def matrix(obj, n):
    return [[scalar(x) for x in sequence(row,n,n,"invalid_matrix_shape")]
            for row in sequence(obj,n,n,"invalid_matrix_shape")]

def hermitian(a):
    n = len(a)
    check(all(abs(a[i][j]-a[j][i].conjugate())<=HERM_TOL
              for i in range(n) for j in range(n)), "not_hermitian")
    return a

def physical(a, tol):
    """Test positivity by Cholesky of Hermitian part plus tol*I."""
    n = len(a)
    m = [[(a[i][j]+a[j][i].conjugate())*.5 for j in range(n)] for i in range(n)]
    for k in range(n):
        d=m[k][k].real+tol
        if d<=0:
            return False
        for i in range(k+1,n):
            for j in range(k+1,n):
                m[i][j]-=m[i][k]*m[k][j]/d
    return True

def time_grid(raw, max_count):
    ts = [real(t,16) for t in sequence(raw,2,max_count,"time_grid_size")]
    check(ts[0]>=0 and all(x<y for x,y in zip(ts,ts[1:])), "invalid_time_order")
    return ts

def unique(pairs):
    out={}
    for k,v in pairs:
        check(k not in out, "duplicate_field")
        out[k]=v
    return out

def no_constant(value):
    raise ModelError("invalid_number")

def parse_model(raw):
    check(type(raw) is bytes and 0<len(raw)<=MAX_INPUT, "input_byte_limit")
    try:
        obj=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=no_constant)
    except ModelError:
        raise
    except (UnicodeError,ValueError,RecursionError):
        raise ModelError("invalid_json") from None
    keys(obj, ("format","times","initial","hamiltonian","observables","density_at"),
         ("drives","collapse"))
    check(obj["format"]==MODEL_FORMAT, "invalid_model_version")
    initial=obj["initial"]
    check(type(initial) is dict and (list(initial) in (["ket"],["density"])), "invalid_initial")
    kind,x=next(iter(initial.items()))
    n=len(sequence(x,2,4,"dimension_limit"))
    if kind=="ket":
        v=[scalar(z) for z in x]
        check(abs(sum(abs(z)**2 for z in v)-1)<=INITIAL_TOL, "initial_not_normalized")
    else:
        v=hermitian(matrix(x,n))
        check(abs(sum(v[i][i] for i in range(n))-1)<=INITIAL_TOL, "initial_not_normalized")
        check(physical(v,INITIAL_TOL), "initial_not_positive")
    times=time_grid(obj["times"],12)
    h=hermitian(matrix(obj["hamiltonian"],n))
    drives=[]
    for term in sequence(obj.get("drives",[]),0,3,"drive_limit"):
        keys(term,("matrix","times","values"))
        ts=time_grid(term["times"],16)
        check(ts[0]<=times[0] and ts[-1]>=times[-1], "drive_does_not_cover_time")
        values=[real(z,4) for z in sequence(term["values"],len(ts),len(ts),"drive_value_count")]
        drives.append((hermitian(matrix(term["matrix"],n)),ts,values))
    collapse=[matrix(z,n) for z in sequence(obj.get("collapse",[]),0,3,"collapse_limit")]
    obs=obj["observables"]
    check(type(obs) is dict and 1<=len(obs)<=5 and all(NAME.fullmatch(k) for k in obs),
          "invalid_observable_names")
    obs={k:hermitian(matrix(a,n)) for k,a in obs.items()}
    at=sequence(obj["density_at"],1,len(times),"density_count")
    check(all(type(i) is int and 0<=i<len(times) for i in at)
          and all(i<j for i,j in zip(at,at[1:])), "invalid_density_index")
    density_entries=n*n*len(at)
    check(density_entries<=50 and (42*density_entries + 20*(len(obs)+1)*len(times)
          + 40*len(obs)+24*len(at)+320)<=MAX_OUTPUT, "density_budget")
    return {"initial":(kind,v),"times":times,"hamiltonian":h,"drives":drives,
            "collapse":collapse,"observables":obs,"density_at":at,"n":n}

def packed_real(x):
    check(isfinite(x),"nonfinite_result")
    return float(format(float(x),".12g")) if x else 0.0

def packed_complex(z):
    return [packed_real(z.real),packed_real(z.imag)]

def solve_model(raw):
    m=parse_model(raw)
    import numpy as np
    import qutip as q
    check(q.__version__=="5.2.0","unsupported_qutip_build")
    times=m["times"]
    kind,initial=m["initial"]
    try:
        def op(a):
            return q.Qobj(np.array(a,dtype=complex),dtype="dense")
        h=op(m["hamiltonian"])
        if m["drives"]:
            h=q.QobjEvo([h]+[[op(a),q.coefficient(np.array(v),tlist=np.array(t),order=1)]
                              for a,t,v in m["drives"]])
        obs={name:op(a) for name,a in m["observables"].items()}
        y=op(initial)
        collapse=[op(a) for a in m["collapse"]]
        options={"method":"adams","nsteps":6000,"atol":1e-10,"rtol":1e-9,
                 "store_states":True,"normalize_output":False}
        if kind=="ket" and not collapse:
            solver="sesolve"
            r=q.sesolve(h,y,times,e_ops=obs,options=options)
        else:
            solver="mesolve"
            r=q.mesolve(h,y,times,c_ops=collapse,e_ops=obs,options=options)
        backend=r.stats.get("method")
        check(backend=="scipy zvode adams" and list(r.times)==times and list(r.e_data)==list(obs)
              and len(r.states)==len(times), "solver_contract_failed")
        tr=herm=0.
        emin=1.
        density=[]
        for i,s in enumerate(r.states):
            a=(s.proj() if s.isket else s).full()
            check(a.shape==(m["n"],m["n"]) and np.isfinite(a).all(),"invalid_density_result")
            tr=max(tr,float(abs(np.trace(a)-1)))
            herm=max(herm,float(np.max(np.abs(a-a.conj().T))))
            emin=min(emin,float(np.min(np.linalg.eigvalsh((a+a.conj().T)*.5))))
            if i in m["density_at"]:
                density.append([i,[[packed_complex(z) for z in row] for row in a]])
        check(tr<=RESULT_TOL and herm<=RESULT_TOL and emin>=-RESULT_TOL,"density_invariant_failed")
        series={}
        for name,values in r.e_data.items():
            check(len(values)==len(times) and all(abs(complex(z).imag)<=RESULT_TOL for z in values),
                  "observable_not_real")
            series[name]=[packed_real(complex(z).real) for z in values]
    except ModelError:
        raise
    except (RuntimeError,ValueError,TypeError,ArithmeticError):
        raise ModelError("solver_failed") from None
    return {"format":RESULT_FORMAT,"model_sha256":sha256(raw).hexdigest(),
            "library":"QuTiP 5.2.0","solver":solver,"backend":backend,"dimension":m["n"],
            "times":times,"observables":series,"density":density,
            "checks":{"trace_error":packed_real(tr),"hermiticity_error":packed_real(herm),
                      "min_eigenvalue":packed_real(emin)}}

def entry(path="/work/model.json"):
    try:
        with open(path,"rb") as inp:
            result=solve_model(inp.read(MAX_INPUT+1))
        encoded=json.dumps(result,ensure_ascii=True,allow_nan=False,separators=(",",":"))
        check(len(encoded)+1<=MAX_OUTPUT,"result_byte_limit")
        print(encoded)
    except (ModelError,OSError) as err:
        problem=str(err) if isinstance(err,ModelError) else "model_unreadable"
        print(json.dumps({"format":"lx-qutip-error-v1","error":problem},separators=(",",":")))
        raise SystemExit(2) from None

