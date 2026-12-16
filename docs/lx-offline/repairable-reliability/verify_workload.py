"""Independent absorbing-chain Poisson uniformization and exact first-passage recursion."""
from ast import literal_eval
import base64,struct
from decimal import Decimal as D,localcontext
from fractions import Fraction as F
from hashlib import sha256

def npy(s,typ,count=None):
    b=base64.b64decode(s,validate=True)
    if b[:8]!=b"\x93NUMPY\x01\x00":raise ValueError("wrong binary version")
    o=10+struct.unpack_from("<H",b,8)[0]
    meta=literal_eval(b[10:o].decode("ascii"))
    if meta.get("descr")!=typ or meta.get("fortran_order") is not False:
        raise ValueError("wrong typed representation")
    if count is None:
        n,q=meta["shape"]
        if q!=2:raise ValueError("wrong rate array")
        vals=list(struct.iter_unpack("<hh",b[o:]))
        if len(vals)!=n:raise ValueError("wrong typed extent")
    else:
        if meta["shape"]!=(count,):raise ValueError("wrong field shape")
        vals=[x[0] for x in struct.iter_unpack("<d",b[o:])]
        if len(vals)!=count:raise ValueError("trailing data")
    return b,vals

def independent(rate,t):
    up=[F(a,16) for a,b in rate]
    down=[F(b,16) for a,b in rate]
    if 0 in up:return None,D(0),D(0)
    # Exact first-passage equation: up_i d_i - down_i d_(i-1) = 1.
    delta=F(0); total=F(0)
    for u,d in zip(up,down,strict=True):
        delta=(1+d*delta)/u;total+=delta
    if not t:return total,D(0),D(0)
    n=len(up)
    U=[D(u.numerator)/D(u.denominator) for u in up]
    B=[D(d.numerator)/D(d.denominator) for d in down]
    peak=max(a+b for a,b in zip(U,B,strict=True))
    lam=peak*t
    w=(-lam).exp()
    cur=[D(1)]+[D(0)]*n
    ans=D(0)
    for j in range(1,350):
        nxt=[D(0)]*(n+1);nxt[n]=cur[n]
        for i in range(n):
            f=cur[i]/peak
            nxt[i]+=cur[i]-f*(U[i]+B[i])
            nxt[i+1]+=f*U[i]
            if i:nxt[i-1]+=f*B[i]
        cur=nxt
        w*=lam/j;ans+=w*cur[-1]
        q=lam/(j+2)
        if q<1:
            tail=w*lam/(j+1)/(1-q)
            if tail<D("1e-62"):return total,ans,tail
    raise ValueError("uniformization failed to reach its error bound")

def check_results(cases,out):
    if out.get("outcome")!="passed" or out.get("kernel")!=["scipy.linalg._basic.solve_banded","numpy.linalg.eigh"]:
        raise ValueError("wrong numerical kernels")
    checked=[]
    with localcontext() as ctx:
        ctx.prec=85
        for c,r in zip(cases,out["cases"],strict=True):
            b,rate=npy(c["rates_npy_base64"],"<i2")
            if r["id"]!=c["id"] or sha256(b).hexdigest()!=r["input_npy_sha256"]:raise ValueError("wrong input identity")
            t=D(c["horizon_hours"])
            mean,fail,tail=independent(rate,t)
            status="failure-unreachable" if mean is None else "solved"
            if status!=r["status"]:raise ValueError("wrong reachability result")
            got=tuple(D(r[k]) for k in ("survival_probability","failure_probability"))
            if not all(0<=a<=1 for a in got) or abs(sum(got)-1)>D("2e-12"):raise ValueError("probability not conserved")
            if (not t or mean is None) and got!=(D(1),D(0)):raise ValueError("expected exact zero failure")
            pe=max(abs(got[0]-(1-fail)),abs(got[1]-fail))
            if pe>D("2e-12"):raise ValueError("independent failure mismatch")
            if mean is None:
                if any(r[k] is not None for k in ("output_npy_base64","output_npy_sha256","mean_first_failure_hours")):
                    raise ValueError("unreachable failure incorrectly represented as finite")
                scale=None
            else:
                b,vals=npy(r["output_npy_base64"],"<f8",3)
                if sha256(b).hexdigest()!=r["output_npy_sha256"]:raise ValueError("output NPY hash")
                m=D(r["mean_first_failure_hours"])
                for gotval,packedval in zip((*got,m),vals,strict=True):
                    if float(gotval)!=packedval:raise ValueError("typed output disagrees with JSON summary")
                exact=D(mean.numerator)/D(mean.denominator)
                scale=abs(m-exact)/exact
                if scale>D("2e-10"):raise ValueError("independent first-passage mismatch")
            checked.append(dict(id=c["id"],status=status,mean_exact_hours=None if mean is None else str(mean),
                                expected_failure_probability=float(fail),max_probability_error=float(pe),
                                mean_relative_error=None if scale is None else float(scale),
                                poisson_tail_bound=float(tail),output_npy_sha256=r["output_npy_sha256"]))
    return dict(cases=checked,scipy=out["scipy"],numpy=out["numpy"])
