"""Independent 80-digit monotone inverse using unfactored fourth powers."""
from decimal import Decimal, localcontext

def certify(c,out):
    with localcontext() as ctx:
        ctx.prec=80
        t,h,a,q,L,U=[Decimal(float(c[k])) for k in ("reference_k","h","alpha","flux","lo_k","hi_k")]
        def g(v):
            return h*(v-t)+a*(v**4-t**4)-q
        fL,fU=g(L),g(U)
        if h==a==0:
            if out!={"state":"unidentifiable"}:raise ValueError("invented identifiable solution")
            return dict(state="unidentifiable")
        if fL>0 or fU<0:
            if out!={"state":"outside-bracket"}:raise ValueError("invented bracketed solution")
            return dict(state="outside-bracket")
        state="bound" if fL==0 or fU==0 else "solved"
        if fL==0:ref=L
        elif fU==0:ref=U
        else:
            lo,hi=L,U
            for _ in range(220):
                x=(lo+hi)/2
                if g(x)<0:lo=x
                else:hi=x
            ref=(lo+hi)/2
        if out["state"]!=state:raise ValueError("incorrect boundary status")
        got=Decimal(float(out["delta_k"]))
        if not L<=got+t<=U:raise ValueError("estimate outside physical bracket")
        de=abs(got-(ref-t)); te=abs(Decimal(float(out["temp_k"]))-ref)
        res=abs(g(got+t))
        slope=h+4*a*ref**3
        tol=Decimal("4e-11")
        if de>tol or te>tol or res>tol*max(Decimal(1),slope):
            raise ValueError("independent temperature or flux residual mismatch")
        return dict(state=state,reference_k=str(+ref),delta_error_k=float(de),
                    temperature_error_k=float(te),flux_residual=float(res))
