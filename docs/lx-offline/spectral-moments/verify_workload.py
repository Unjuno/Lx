"""Exact Fraction integral of the interpolating Lagrange basis."""
from fractions import Fraction as F
from decimal import Decimal as D,localcontext

def quadrature_weights(x):
    w=[F(0) for _ in x]
    for a in range(0,len(x)-2,2):
        tri=x[a:a+3]; l=tri[0];r=tri[-1]
        for j,xj in enumerate(tri):
            u,v=[t for i,t in enumerate(tri) if i!=j]
            # Integral of (t-u)(t-v) / ((xj-u)(xj-v)).
            w[a+j]+=((r**3-l**3)/3-(u+v)*(r*r-l*l)/2+u*v*(r-l))/((xj-u)*(xj-v))
    if any(q<0 for q in w):raise ValueError("oracle observed a negative quadrature weight")
    return w

def decimal(x):
    return D(x.numerator)/D(x.denominator)

def check_results(cases,out):
    if out.get("kernel")!="scipy.integrate._quadrature.simpson" or out.get("outcome")!="passed":
        raise ValueError("original SciPy Simpson not used")
    result=[]; vals={}
    with localcontext() as ctx:
        ctx.prec=80
        for c,g in zip(cases,out["cases"],strict=True):
            i=c["id"]
            if g["id"]!=i:raise ValueError("fixture id mismatch")
            x=list(map(F,c["offset_ghz"]));y=list(map(F,c["power_uw_per_ghz"]))
            w=quadrature_weights(x)
            a=sum(q*v for q,v in zip(w,y))
            if not a:
                status="unresolved-support" if any(y) else "zero-power"
                if g["status"]!=status or g["area_uw"]!=0 or any(g[k] is not None for k in
                       ("centroid_offset_ghz","centroid_ghz","rms_width_ghz")):raise ValueError("zero-power misuse")
                result.append(dict(id=i,status=status));continue
            if g["status"]!="ok":raise ValueError("nonzero line unavailable")
            mean=sum(q*u*v for q,u,v in zip(w,x,y))/a
            var=sum(q*(u-mean)**2*v for q,u,v in zip(w,x,y))/a
            target=dict(area_uw=decimal(a),centroid_offset_ghz=decimal(mean),
                        centroid_ghz=decimal(F(c["center_ghz"])+mean),rms_width_ghz=decimal(var).sqrt())
            errs={}
            for k,ref in target.items():
                got=D(g[k]);err=abs(got-ref)/max(D(1),abs(ref))
                if not got.is_finite() or err>D("3e-12"):raise ValueError("quadrature reference mismatch: "+k)
                errs[k]=float(err)
            if i=="quadratic-symmetric" and (a!=F(32,3) or mean!=0):
                raise ValueError("independent manufactured analytic area/centroid")
            vals[i]=(a,mean,var)
            result.append(dict(id=i,status="ok",area_exact=str(a),centroid_offset_exact=str(mean),
                               variance_exact=str(var),max_scaled_error=max(errs.values())))
        if {"asymmetric-irregular","amplitude-x3"}<=vals.keys():
            a,m,s=vals["asymmetric-irregular"]
            if vals["amplitude-x3"]!=(3*a,m,s):raise ValueError("amplitude invariance")
    return dict(scipy=out["scipy"],cases=result)
