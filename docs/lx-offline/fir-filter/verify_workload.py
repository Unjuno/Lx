"""Independent exact tap-and-delay arithmetic plus impulse DTFT."""
from fractions import Fraction
import mpmath as mp

def reference(b,a,x,zi):
    b=[Fraction(float(v))/Fraction(float(a)) for v in b]
    x=list(map(lambda v:Fraction(float(v)),x))
    init=list(map(lambda v:Fraction(float(v)),zi))
    # Direct indexed weights; no convolution routine and no target state update.
    n=len(x); m=len(b)-1
    full=[sum((b[j]*x[k-j] for j in range(m+1) if 0<=k-j<n),Fraction(0))
          +(init[k] if k<m else 0) for k in range(n+m)]
    return full[:n],full[n:]

def compare(ref,got):
    errors=[abs(float(a)-float(b)) for a,b in zip(ref,got,strict=True)]
    if any(e>2e-13*max(1.,abs(float(v))) for e,v in zip(errors,ref,strict=True)):
        raise ValueError("FIR boundary/output mismatch")
    return max(errors,default=0.)

def dtft(h,f,fs):
    with mp.workdps(80):
        return complex(sum(mp.mpf(float(v))*mp.expj(-2*mp.pi*mp.mpf(float(f))*k/fs) for k,v in enumerate(h)))

def check_results(cases,out):
    if out.get("outcome")!="passed" or out.get("api_module")!="scipy.signal._signaltools":
        raise ValueError("missing original SciPy FIR")
    cert=[]
    for c,r in zip(cases,out["cases"],strict=True):
        if c["id"]!=r["id"]:raise ValueError("wrong fixture")
        b,a,x,z=(c[k] for k in ("b","a","x","zi"))
        y,tail=reference(b,a,x,z)
        err=max(compare(y,r["output"]),compare(y,r["chunked"]),compare(tail,r["tail"]))
        ends=[]; k=0
        for n,observed in zip(c["chunks"],r["states"],strict=True):
            k+=n
            state=reference(b,a,x[:k],z)[1]
            err=max(err,compare(state,observed));ends.append([str(v) for v in state])
        row=dict(id=c["id"],output=[str(v) for v in y],tail=[str(v) for v in tail],
                 states=ends,max_abs=err)
        freq=c["frequency"]
        if freq:
            outfreq=r["frequency"]
            taps=[Fraction(float(v))/Fraction(float(a)) for v in b]
            row["impulse_error"]=compare(taps,outfreq["impulse"])
            row["grid_error"]=compare(freq["hz"],outfreq["hz"])
            errs=[abs(complex(float(v),float(w))-dtft(taps,t,freq["fs"])) for (v,w),t in
                  zip(outfreq["response"],freq["hz"],strict=True)]
            row["dtft_max_error"]=max(errs)
            if row["dtft_max_error"]>2e-13:raise ValueError("FIR impulse versus SOS response mismatch")
        elif r["frequency"] is not None:raise ValueError("unexpected response")
        cert.append(row)
    return dict(scipy=out["scipy"],cases=cert)
