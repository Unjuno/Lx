"""Explicit tensor contractions and analytic spectra, independent of QuTiP."""
from hashlib import sha256
import json
from math import isfinite,log2,sqrt
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
KINDS=("bell","noisy","correlated","qubit-qutrit","invalid-psd")
TOL=3e-7
INVARIANT=2e-8

def need(ok,m):
    if not ok:
        raise ValueError(m)

def h(s):
    return sha256(s).hexdigest()

def cpx(v):
    if type(v) is list:
        need(len(v)==2 and all(type(x) in (int,float) and isfinite(x) for x in v),"invalid complex")
        return complex(*v)
    need(type(v) in (int,float) and isfinite(v),"invalid scalar")
    return complex(v)

def mat(x):
    return tuple(tuple(map(cpx,r)) for r in x)

def mul(a,b):
    return tuple(tuple(sum(a[i][k]*b[k][j] for k in range(len(a))) for j in range(len(a))) for i in range(len(a)))

def diag(x):
    return tuple(tuple(v if i==j else 0 for j,v in enumerate(x)) for i in range(len(x)))

def tr(a):
    return sum(a[i][i] for i in range(len(a)))

def adj(a):
    return tuple(tuple(a[j][i].conjugate() for j in range(len(a))) for i in range(len(a)))

def diff(a,b):
    need(len(a)==len(b) and all(len(r)==len(s) for r,s in zip(a,b)),"matrix shape mismatch")
    return max(abs(v-w) for r,s in zip(a,b) for v,w in zip(r,s))

def reduce(rho,n,m):
    ar=tuple(tuple(sum(rho[i*m+k][j*m+k] for k in range(m)) for j in range(n)) for i in range(n))
    br=tuple(tuple(sum(rho[k*m+i][k*m+j] for k in range(n)) for j in range(m)) for i in range(m))
    transpose=tuple(tuple(rho[(a//m)*m+(b%m)][(b//m)*m+(a%m)] for b in range(n*m)) for a in range(n*m))
    return ar,br,transpose

def spectrum_residual(a,s):
    # Trace powers 1..n identify the eigenvalue multiset through Newton identities.
    need(len(a)==len(s),"incompatible spectrum")
    powers=a
    worst=0.
    for k in range(1,len(a)+1):
        worst=max(worst,abs(tr(powers)-sum(x**k for x in s)))
        powers=mul(powers,a)
    return worst

def binary_entropy(s):
    return -sum(x*log2(x) for x in s if x>0)

def ref(kind):
    p=sqrt(.625)
    if kind=="bell":
        sa=sb=[.5,.5];sab=[0,0,0,1];spt=[-.5,.5,.5,.5];concurrence=1.;ra=rb=diag(sa)
    elif kind=="noisy":
        sa=sb=[.5,.5];sab=[.1,.1,.1,.7];spt=[-.2,.4,.4,.4];concurrence=.4;ra=rb=diag(sa)
    elif kind=="correlated":
        sa=[.25,.75];sb=[(1-p)/2,(1+p)/2];sab=[0,0,.25,.75];spt=sab;concurrence=0.
        ra=diag([.75,.25]);rb=((.625,.375),(.375,.375))
    elif kind=="qubit-qutrit":
        sa=[.2,.8];sb=[0,.2,.8];sab=[0,0,0,0,0,1];spt=[-.4,0,0,.2,.4,.8];concurrence=None
        ra=diag([.8,.2]);rb=diag([0,.8,.2])
    else:
        raise ValueError(kind)
    ea,eb,eab=map(binary_entropy,(sa,sb,sab))
    n=sum(-x for x in spt if x<0)
    metrics={"negativity":n,"log_negativity_bits":log2(1+2*n),"entropy_a_bits":ea,
             "entropy_b_bits":eb,"entropy_ab_bits":eab,"mutual_information_bits":ea+eb-eab,
             "purity":sum(x*x for x in sab),"concurrence":concurrence}
    return {"ra":ra,"rb":rb,"sa":sa,"sb":sb,"sab":sab,"spt":spt,"metrics":metrics}

def input_file(kind):
    return (HERE/f"model-{kind}.json").read_bytes()

def independent_oracle():
    out={}
    for k in KINDS[:-1]:
        raw=input_file(k)
        m=json.loads(raw)
        rho=mat(m["density"])
        a,b,pt=reduce(rho,*m["dims"])
        r=ref(k)
        reductions=max(diff(a,r["ra"]),diff(b,r["rb"]))
        moments=max(spectrum_residual(x,r[s]) for x,s in ((rho,"sab"),(a,"sa"),(b,"sb"),(pt,"spt")))
        direct_purity=sum(abs(x)**2 for row in rho for x in row)
        need(reductions<1e-14 and moments<1e-13
             and abs(direct_purity-r["metrics"]["purity"])<1e-14,"closed forms do not match input")
        out[k]={"model_sha256":h(raw),"marginal_residual":reductions,"spectrum_power_residual":moments,
                "expected":r["metrics"]}
    return {"status":"independent_bipartite_oracle_pass","guest_calls":0,"models":out}

def recover(journal):
    terminal=json.loads((journal/"guest-terminal.json").read_bytes())
    start=json.loads((journal/"guest-attempt.json").read_bytes())
    fields=("wasm_sha256","zip_sha256","loader_sha256","adapter_sha256","code_sha256","inputs","fuel_cap")
    need(all(k in start and start[k]==terminal.get(k) for k in fields),"receipt identity mismatch")
    need(start["status"]=="started" and start["stop_observed"] is False
         and terminal["status"]=="bipartite_wasi_pass" and terminal["stop_observed"] is True
         and terminal["guest_calls"]==1 and terminal["exit_code"]==0 and terminal["termination"] is None,
         "guest terminal not proven")
    need(start["fuel_cap"]==650_000_000 and 0<terminal["fuel_used"]<=start["fuel_cap"],"invalid fuel receipt")
    need(list(start["inputs"])==list(terminal["exports"])==list(KINDS),"missing output")
    emitted=bytearray()
    verified={}
    for k in KINDS:
        inp=input_file(k)
        inp_sha=h(inp)
        need(inp_sha==start["inputs"][k],"model hash differs")
        a=terminal["exports"][k]
        need(a["file"]==f"result-{k}.json","bad result path")
        raw=(journal/a["file"]).read_bytes()
        need(len(raw)==a["bytes"] and h(raw)==a["sha256"],"result hash differs")
        emitted+=raw
        model=json.loads(inp)
        x=json.loads(raw)
        need(x["model_sha256"]==inp_sha,"result/model hash mismatch")
        if k=="invalid-psd":
            need(x["format"]=="lx-qutip-bipartite-error-v1" and x["error"]=="density_not_positive",
                 "nonpositive input was accepted")
            verified[k]={"rejected":True,"sha256":a["sha256"]}
            continue
        need(x["format"]=="lx-qutip-bipartite-result-v1" and x["library"]=="QuTiP 5.2.0"
             and x["dims"]==model["dims"],"result contract mismatch")
        r=ref(k)
        marginals=(mat(x["reduced_a"]),mat(x["reduced_b"]))
        reduce_err=max(diff(m,r[z]) for m,z in zip(marginals,("ra","rb")))
        tr_err=max(abs(tr(m)-1) for m in marginals)
        herm_err=max(diff(m,adj(m)) for m in marginals)
        sp_error=0.
        for akey,rkey in (("eigenvalues_ab","sab"),("pt_b_eigenvalues","spt")):
            have=x[akey]; want=r[rkey]
            need(len(have)==len(want) and all(type(v) in (int,float) and isfinite(v) for v in have),"bad spectrum")
            sp_error=max(sp_error,max(abs(v-w) for v,w in zip(have,want)))
        need(x["eigenvalues_ab"][0]>=-INVARIANT
             and len(x["trace_error_ab_a_b_pt"])==4
             and all(type(t) in (int,float) and 0<=t<=INVARIANT for t in x["trace_error_ab_a_b_pt"]),
             "quantum invariants failed")
        want=r["metrics"]
        got=x["metrics"]
        need(got.keys()==want.keys(),"missing metrics")
        e={}
        for q,w in want.items():
            g=got[q]
            if w is None:
                need(g is None,"concurrence would be invalid outside 2x2")
            else:
                need(type(g) in (int,float) and isfinite(g),"nonfinite diagnostic")
                e[q]=abs(g-w)
        need(max(e.values())<=TOL and sp_error<=TOL and reduce_err<=TOL
             and tr_err<=INVARIANT and herm_err<=INVARIANT,"independent numerical agreement failed")
        verified[k]={"density_error":reduce_err,"spectrum_error":sp_error,"trace_error":tr_err,
                     "hermiticity_error":herm_err,"metric_errors":e,"result_sha256":h(raw),
                     "measured_negativity":got["negativity"],"measured_concurrence":got["concurrence"],
                     "measured_mutual_information":got["mutual_information_bits"]}
    need(len(emitted)==terminal["stdout_bytes"] and h(emitted)==terminal["stdout_sha256"],"stdout evidence mismatch")
    return {"status":"independent_bipartite_recovery_pass","guest_calls":0,"models":verified}

if __name__=="__main__":
    argv=sys.argv[1:]
    need(argv==["oracle"] or len(argv)==2 and argv[0]=="recover","usage: oracle | recover JOURNAL")
    out=independent_oracle() if argv[0]=="oracle" else recover(Path(argv[1]))
    print(json.dumps(out,sort_keys=True,separators=(",",":")))
