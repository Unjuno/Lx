"""Independent Decimal line profiles and rational panel weights, not SciPy or NumPy."""
from decimal import Decimal as D,localcontext
from hashlib import sha256
from pathlib import Path

here=Path(__file__).resolve().parent
def pinned(path,digest):
    b=path.read_bytes()
    if sha256(b).hexdigest()!=digest:raise ValueError("upstream verifier changed")
    scope={"__file__":str(path)}
    exec(compile(b,str(path),"exec"),scope)
    return scope
_voigt=pinned(here.parent/"voigt-spectroscopy"/"verify_workload.py",
              "7ca95d90e842c69c443c865939121f604e264de2e35a8e0c18f2566605e2657c")
_mom=pinned(here.parent/"spectral-moments"/"verify_workload.py",
            "d0b8bd652c84a6690cab2d2355a680e4c2d97ac7c7708850770b0fca58f4c9ca")

def references(c):
    x=list(map(D,c["offset_ghz"]))
    y=list(map(D,c["observed_uw_per_ghz"]))
    w=list(map(_mom["decimal"],_mom["quadrature_weights"](list(map(_mom["F"],x)))))
    def integral(z):return sum(a*b for a,b in zip(w,z,strict=True))
    pi=16*_voigt["atan"](D(1)/5)-4*_voigt["atan"](D(1)/239)
    basis=[]
    for l in c["lines"]:
        center,s,g=map(D,(l["center_ghz"],l["sigma_ghz"],l["gamma_ghz"]))
        raw=[_voigt["density"](t-center,s,g,pi) for t in x]
        a=integral(raw)
        basis.append([r/a for r in raw])
    return x,y,basis,integral

def check_results(cases,out):
    if out.get("outcome")!="passed" or out.get("api")!=["voigt_profile","scipy.integrate._quadrature.simpson","numpy.linalg.eigh"]:
        raise ValueError("wrong original kernels")
    report=[]
    with localcontext() as ctx:
        ctx.prec=240
        for c,r in zip(cases,out["cases"],strict=True):
            i=c["id"]
            if i!=r["id"]:raise ValueError("wrong fixture")
            x,y,(p,q),I=references(c)
            observed=I(y)
            er=[]
            def ck(k,a,b):
                err=abs(D(a)-b)/max(D(1),abs(b))
                if err>D("2e-10"):raise ValueError("independent "+k+" mismatch")
                er.append(float(err))
            ck("observed",r["observed_uw"],observed)
            u=v=ratio=None
            if not any(y):status="zero-observation"
            elif not observed:status="unresolved-support"
            else:
                a=I([z*z for z in p]); b=I([u*v for u,v in zip(p,q,strict=True)]);d=I([z*z for z in q])
                det=a*d-b*b
                high=(a+d+((a-d)**2+4*b*b).sqrt())/2
                ratio=max(D(0),det)/(high*high)
                ck("conditioning",r["gram_ratio"],ratio)
                if ratio<=D("1e-8"):status="indistinguishable-lines"
                else:
                    m=I([z*q0 for z,q0 in zip(p,y,strict=True)])
                    n=I([z*q0 for z,q0 in zip(q,y,strict=True)])
                    u=(d*m-b*n)/det;v=(a*n-b*m)/det
                    status="negative-component" if min(u,v)<-D("1e-11")*max(1,abs(u),abs(v)) else "ok"
            if r["status"]!=status:raise ValueError("wrong physical diagnosis")
            if status=="ok":
                u=max(u,0);v=max(v,0)
                fit=[u*a+v*b for a,b in zip(p,q,strict=True)]
                rms=(I([(a-b)**2 for a,b in zip(fit,y,strict=True)])/(x[-1]-x[0])).sqrt()
                for f,ref in zip(r["powers_uw"],(u,v),strict=True):ck("component",f,ref)
                ck("recovered",r["recovered_uw"],u+v);ck("rms",r["residual_rms_uw_per_ghz"],rms)
            elif any(r[k] is not None for k in ("powers_uw","recovered_uw","residual_rms_uw_per_ghz")):
                raise ValueError("ambiguous spectra cannot report fitted components")
            report.append(dict(id=i,status=status,max_scaled_error=max(er),reference_gram_ratio=None if ratio is None else float(ratio),
                               recovered_components=None if status!="ok" else [float(u),float(v)]))
    return dict(cases=report,scipy=out["scipy"],numpy=out["numpy"])
