"""Independent high-precision complement and conduction identities."""
from decimal import Decimal as D,localcontext

FIELDS=("depth_m","time_s","diffusivity_m2_s","conductivity_w_m_k","step_k")

def atan_small(x):
    t=x; total=t
    for j in range(1,260):
        t=-t*x*x
        total+=t/(2*j+1)
    return total

def erfc_series(x,pi):
    # Integrate the Taylor expansion for exp(-s²) term by term from zero to x.
    t=x; total=t
    for j in range(1,2000):
        t=-t*x*x*D(2*j-1)/(D(j)*D(2*j+1))
        total+=t
        if j>x*x and abs(t)<D("1e-150"):
            break
    else:raise ValueError("nonconvergent reference")
    return 1-2*total/pi.sqrt()

def check_results(cases,out):
    if out.get("outcome")!="passed" or out.get("features")!=["erfc","erfcx"]:
        raise ValueError("missing original SciPy functions")
    cert=[]; rmap={}
    with localcontext() as ctx:
        ctx.prec=250
        pi=16*atan_small(D(1)/5)-4*atan_small(D(1)/239)
        for c,r in zip(cases,out["cases"],strict=True):
            i=c["id"]
            if i!=r["id"]:raise ValueError("fixture ID mismatch")
            z,t,a,k,d=[D(c[f]) for f in FIELDS]
            eta=z/(2*(a*t).sqrt())
            tail=erfc_series(eta,pi)
            esc=(eta*eta).exp()
            q=k*d/(esc*(pi*a*t).sqrt())
            E=2*k*d*(t/(pi*a)).sqrt()
            ex=dict(eta=eta,ratio=tail,scaled_ratio=tail*esc,temperature_step_k=d*tail,
                    inward_flux_w_m2=q,stored_energy_j_m2=E)
            errs=[]
            for key,ref in ex.items():
                got=D(r[key])
                if not got.is_finite():raise ValueError("nonfinite result")
                er=abs(got-ref)/abs(ref) if ref else abs(got)
                if er>(D("2e-12") if ref else 0):
                    raise ValueError("conduction oracle mismatch: "+key)
                errs.append(float(er))
            cert.append(dict(id=i,eta=str(eta),ratio=str(tail.normalize()),
                             max_scaled_error=max(errs)))
            rmap[i]=r
        if {"surface","surface-time-x4"}<=rmap.keys():
            a0=rmap["surface"]; a1=rmap["surface-time-x4"]
            for u,v in ((D(a0["stored_energy_j_m2"])*2,D(a1["stored_energy_j_m2"])),
                        (D(a0["inward_flux_w_m2"])/2,D(a1["inward_flux_w_m2"]))):
                if abs(u-v)>D("2e-12")*abs(u):raise ValueError("surface time-scaling check")
        if {"surface","near","deep","far-tail"}<=rmap.keys():
            rat=[D(rmap[i]["ratio"]) for i in ("surface","near","deep","far-tail")]
            if not (rat[0]==1 and all(x>y>0 for x,y in zip(rat,rat[1:]))):
                raise ValueError("invalid depth monotonicity")
    return dict(scipy=out["scipy"],cases=cert)
