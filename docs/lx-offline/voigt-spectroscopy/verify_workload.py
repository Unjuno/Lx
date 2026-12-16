"""Independent Voigt reference from closed-form limits and Decimal complex series."""
from decimal import Decimal as D,localcontext

ZERO=D(0)
ONE=D(1)

def cmul(a,b):
    x,y=a;u,v=b
    return x*u-y*v,x*v+y*u

def atan(x):
    t=x; out=t
    for n in range(1,220):
        t=-t*x*x
        out+=t/(2*n+1)
    return out

def sincos(x,pi):
    u=x%(2*pi)
    if u>pi:u-=2*pi
    if u< -pi:u+=2*pi
    s=u;c=ONE;ts=u;tc=ONE
    for j in range(1,300):
        ts=-ts*u*u/(2*j*(2*j+1))
        tc=-tc*u*u/((2*j-1)*2*j)
        s+=ts;c+=tc
        if max(abs(ts),abs(tc))<D("1e-175"):return s,c
    raise ValueError("trigonometric reference did not converge")

def erfc_complex(u,pi):
    u2=cmul(u,u)
    r=u; v,w=u
    guard=2*(u[0]*u[0]+u[1]*u[1])+3
    for n in range(1,2000):
        k=-D(2*n-1)/(D(n)*(2*n+1))
        r=tuple(y*k for y in cmul(r,u2))
        v+=r[0];w+=r[1]
        if n>guard and abs(r[0])+abs(r[1])<D("1e-175"):
            return 1-2*v/pi.sqrt(),-2*w/pi.sqrt()
    raise ValueError("complement reference did not converge")

def density(x,s,g,pi):
    if not s:return g/(pi*(x*x+g*g))
    if not g:return (-x*x/(2*s*s)).exp()/((2*pi).sqrt()*s)
    # u = -i*(x+i*gamma)/(sigma*sqrt(2)); V = Re(exp(u²)*erfc(u))/(sigma*sqrt(2*pi)).
    root2=D(2).sqrt()
    u=(g/(s*root2),-x/(s*root2))
    z=cmul(u,u)
    sin,cos=sincos(z[1],pi)
    rr,ri=erfc_complex(u,pi)
    return z[0].exp()*(cos*rr-sin*ri)/(s*(2*pi).sqrt())

def check_results(cases,out):
    if out.get("kernel")!="voigt_profile" or out.get("outcome")!="passed":raise ValueError("wrong backend")
    cert=[];values={}
    with localcontext() as ctx:
        ctx.prec=240
        pi=16*atan(ONE/5)-4*atan(ONE/239)
        for c,r in zip(cases,out["cases"],strict=True):
            s,g=map(D,(c["sigma_ghz"],c["gamma_ghz"]))
            i=c["id"];limit="gaussian" if not g else ("lorentz" if not s else "voigt")
            if i!=r["id"] or limit!=r["limit"]:raise ValueError("wrong line classification")
            vals=list(map(D,r["profile_per_ghz"])); x=list(map(D,c["offset_ghz"]))
            ref=[density(j,s,g,pi) for j in x]
            err=max(abs(v-z)/z for v,z in zip(vals,ref,strict=True))
            if err>D("3e-12") or min(vals)<=0: raise ValueError("line reference mismatch")
            for j,v in zip(x,vals):
                for k,w in zip(x,vals):
                    if j==-k and abs(v-w)>D("1e-12")*max(v,w):
                        raise ValueError("line symmmetry")
            values[i]=vals
            cert.append(dict(id=i,limit=limit,max_relative_error=float(err),
                             minimum_per_ghz=float(min(vals)),points=len(vals)))
        if {"mixed","scaled-mixed"}<=values.keys():
            for a,b in zip(values["mixed"],values["scaled-mixed"],strict=True):
                if abs(a-2*b)>D("1e-12")*a:raise ValueError("frequency rescaling mismatch")
    return dict(cases=cert,scipy=out["scipy"])
