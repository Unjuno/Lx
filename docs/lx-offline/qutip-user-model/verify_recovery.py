"""Fresh-process recovery verification, with independent lab-frame RK4."""
from cmath import exp
from hashlib import sha256
from math import ceil, cos, isfinite, sin
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
KINDS=("open","closed")
NERR=2e-6
TERR=2e-8

def need(q,msg):
    if not q:
        raise ValueError(msg)

def digest(raw):
    return sha256(raw).hexdigest()

def cpx(x):
    if type(x) is list:
        need(len(x)==2 and all(finite(v) for v in x),"bad complex pair")
        return complex(*x)
    need(finite(x),"bad scalar")
    return complex(x)

def finite(z):
    return type(z) in (int,float) and isfinite(z)

def mat(rows):
    return tuple(tuple(map(cpx,row)) for row in rows)

def mm(a,b):
    n=len(a)
    return tuple(tuple(sum(a[i][k]*b[k][j] for k in range(n)) for j in range(n)) for i in range(n))

def adj(a):
    return tuple(tuple(a[j][i].conjugate() for j in range(len(a))) for i in range(len(a)))

def plus(a,b,c):
    return tuple(tuple(x+c*y for x,y in zip(r,s)) for r,s in zip(a,b))

def tr(a):
    return sum(a[i][i] for i in range(len(a)))

def delta(a,b):
    return max(abs(x-y) for r,s in zip(a,b) for x,y in zip(r,s))

def shifted_psd(a):
    # Independent from adapter validation: Sylvester determinants of rho + eps I.
    def det(rows):
        if not rows:
            return 1
        return sum((-1)**j*x*det(tuple(r[:j]+r[j+1:] for r in rows[1:]))
                   for j,x in enumerate(rows[0]))
    shifted=tuple(tuple((x+a[j][i].conjugate())/2+(TERR if i==j else 0)
                        for j,x in enumerate(row)) for i,row in enumerate(a))
    return all(det(tuple(row[:k] for row in shifted[:k])).real>0
               for k in range(1,len(a)+1))

def expectation(op,rho):
    x=tr(mm(op,rho))
    need(abs(x.imag)<1e-10,"reference observable not real")
    return x.real

def closed_form(kind,t):
    if kind=="open":
        if t<=.5:
            pulse=.6*t*t
        elif t<=1.5:
            x=t-.5
            pulse=.15+.6*x-.2*x*x
        else:
            x=t-1.5
            pulse=.55+.2*x-.6*x*x
        p=.6*exp(-.25*t).real
        c=(.2+.1j)*exp(-.25*t+1j*(.8*t+pulse))
        return ((1-p,c),(c.conjugate(),p))
    if t<=1:
        phase=t+.5*t*t
    else:
        x=t-1
        phase=1.5+2*x-x*x
    v=(cos(phase/2),sin(phase/2),0.)
    return tuple(tuple(v[i]*v[j] for j in range(3)) for i in range(3))

def integrate(model):
    """Independent analytic-agnostic Lindblad RK4 consuming the same model data."""
    h0=mat(model["hamiltonian"])
    drives=[(mat(d["matrix"]),d["times"],d["values"]) for d in model.get("drives",[])]
    jumps=[(p,adj(p),mm(adj(p),p)) for p in map(mat,model.get("collapse",[]))]
    initial=model["initial"]
    if "density" in initial:
        rho=mat(initial["density"])
    else:
        v=tuple(map(cpx,initial["ket"]))
        rho=tuple(tuple(x*y.conjugate() for y in v) for x in v)
    def rhs(t,r):
        h=h0
        for a,ts,v in drives:
            for i in range(len(ts)-1):
                if t<=ts[i+1] or i==len(ts)-2:
                    d=(t-ts[i])/(ts[i+1]-ts[i])
                    h=plus(h,a,v[i]+d*(v[i+1]-v[i]))
                    break
        p=plus(mm(h,r),mm(r,h),-1)
        result=tuple(tuple(-1j*x for x in row) for row in p)
        for c,cd,cdc in jumps:
            result=plus(result,mm(mm(c,r),cd),1)
            result=plus(result,mm(cdc,r),-.5)
            result=plus(result,mm(r,cdc),-.5)
        return result
    states=[rho]
    grid=model["times"]
    for start,end in zip(grid,grid[1:]):
        subgrid=[start]+sorted({x for _,ts,_ in drives for x in ts if start<x<end})+[end]
        for aa,bb in zip(subgrid,subgrid[1:]):
            n=ceil((bb-aa)*512)
            d=(bb-aa)/n
            for i in range(n):
                t=aa+d*i
                k1=rhs(t,rho)
                k2=rhs(t+d/2,plus(rho,k1,d/2))
                k3=rhs(t+d/2,plus(rho,k2,d/2))
                k4=rhs(t+d,plus(rho,k3,d))
                rho=plus(rho,plus(plus(plus(k1,k2,2),k3,2),k4,1),d/6)
        states.append(rho)
    return states

def oracle():
    out={}
    for kind in KINDS:
        raw=(HERE/f"model-{kind}.json").read_bytes()
        m=json.loads(raw)
        states=integrate(m)
        error=max(delta(a,closed_form(kind,t)) for t,a in zip(m["times"],states))
        need(error<=5e-11,"independent RK4 and analytic reference disagree")
        out[kind]={"model_sha256":digest(raw),"rk4_vs_analytic":error,
                   "final_observables":{k:expectation(mat(a),states[-1]) for k,a in m["observables"].items()}}
    return {"status":"independent_reference_pass","guest_calls":0,"models":out}

def recover(bundle):
    terminal=json.loads((bundle/"guest-terminal.json").read_bytes())
    start=json.loads((bundle/"guest-attempt.json").read_bytes())
    identifiers=("wasm_sha256","zip_sha256","loader_sha256","adapter_sha256","code_sha256","inputs","fuel_cap")
    need(all(k in start and start[k]==terminal.get(k) for k in identifiers),"receipt mismatch")
    need(start["status"]=="started" and start["stop_observed"] is False,"invalid start")
    need(terminal["status"]=="data_model_wasi_pass" and terminal["stop_observed"] is True
         and terminal["guest_calls"]==1 and terminal["exit_code"]==0 and terminal["termination"] is None,
         "no successful result to recover")
    need(start["fuel_cap"]==650_000_000 and 0<terminal["fuel_used"]<=start["fuel_cap"],
         "invalid fuel receipt")
    need(set(terminal["exports"])==set(start["inputs"])==set(KINDS),"invalid export set")
    serialized=bytearray()
    metrics={}
    for kind in KINDS:
        user_bytes=(HERE/f"model-{kind}.json").read_bytes()
        m=json.loads(user_bytes)
        rec=terminal["exports"][kind]
        independently_verified=digest(user_bytes)
        need(start["inputs"][kind]==independently_verified,"input SHA-256 mismatch")
        need(rec["file"]==f"result-{kind}.json","invalid export filename")
        raw=(bundle/rec["file"]).read_bytes()
        need(len(raw)==rec["bytes"] and digest(raw)==rec["sha256"],"export SHA-256 mismatch")
        serialized.extend(raw)
        g=json.loads(raw)
        need(g["format"]=="lx-qutip-result-v1" and g["model_sha256"]==independently_verified,"result-input mismatch")
        need(g["solver"]==("mesolve" if kind=="open" else "sesolve") and g["backend"]=="scipy zvode adams"
             and g["library"]=="QuTiP 5.2.0","solver provenance mismatch")
        n=len(m["hamiltonian"])
        need(g["dimension"]==n and g["times"]==m["times"],"shape/time mismatch")
        expected_states=[closed_form(kind,t) for t in g["times"]]
        err={}
        need(list(g["observables"])==list(m["observables"]),"observable names/order mismatch")
        for name,w in g["observables"].items():
            op=mat(m["observables"][name])
            need(len(w)==len(expected_states) and all(finite(x) for x in w),"series mismatch")
            err[name]=max(abs(x-expectation(op,rho)) for x,rho in zip(w,expected_states))
        need([i for i,_ in g["density"]]==m["density_at"],"density index mismatch")
        dens=[]; tre=[]; herme=[]; positive=[]
        for i,a0 in g["density"]:
            a=mat(a0)
            need(len(a)==n and all(len(row)==n for row in a),"invalid state matrix")
            dens.append(delta(a,expected_states[i]))
            tre.append(abs(tr(a)-1))
            herme.append(delta(a,adj(a)))
            positive.append(shifted_psd(a))
        need(max(err.values())<=NERR and max(dens)<=NERR,"observable/density reference disagreement")
        calc=g["checks"]
        need(all(positive) and max(tre)<=TERR and max(herme)<=TERR and all(finite(v) for v in calc.values())
             and 0<=calc["trace_error"]<=TERR and 0<=calc["hermiticity_error"]<=TERR
             and calc["min_eigenvalue"]>=-TERR, "result state invariant")
        metrics[kind]={"measurements":len(expected_states),"stored_states":len(dens),
                       "observable_error":err,"density_max_error":max(dens),
                       "recovered_trace_error":max(tre),"recovered_hermiticity_error":max(herme),
                       "min_eigenvalue_reported":calc["min_eigenvalue"],"recovered_psd":all(positive),"bytes":len(raw),
                       "sha256":rec["sha256"]}
    need(len(serialized)==terminal["stdout_bytes"] and digest(serialized)==terminal["stdout_sha256"],
         "whole-output SHA-256 mismatch")
    return {"status":"independent_recovery_pass","guest_calls":0,"artifact_order":KINDS,"models":metrics}

if __name__=="__main__":
    a=sys.argv[1:]
    need(a==["oracle"] or len(a)==2 and a[0]=="recover","usage: oracle | recover JOURNAL")
    print(json.dumps(oracle() if a[0]=="oracle" else recover(Path(a[1])),sort_keys=True,separators=(",",":")))

