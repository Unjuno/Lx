from decimal import Decimal
from math import isfinite

def require(ok,msg):
    if not ok: raise ValueError(msg)

def independent(case,dps):
    import mpmath as mp
    with mp.workdps(dps):
        obs=case["observations"]
        rows=[[mp.mpf(str(x)) for x in sample] for sample in obs]
        span=rows[-1][0]-rows[0][0]
        u=[(t-rows[0][0])/span for t,_,_ in rows]
        ys=[y for _,y,_ in rows]
        w=[1/s**2 for _,_,s in rows]
        lo,hi=[mp.mpf(str(q)) for q in case["decay_span_bounds"]]
        sw=mp.fsum(w)
        ym=mp.fsum(wi*yi for wi,yi in zip(w,ys))/sw

        def profile(v):
            x=[mp.exp(-v*q) for q in u]
            xm=mp.fsum(a*b for a,b in zip(w,x))/sw
            centered=[q-xm for q in x]
            # Weighted centered covariance ratio, independent of LAPACK.
            amplitude=mp.fsum(wi*zi*(yi-ym) for wi,zi,yi in zip(w,centered,ys))/mp.fsum(wi*zi**2 for wi,zi in zip(w,centered))
            offset=ym-amplitude*xm
            residuals=[offset+amplitude*xi-yi for xi,yi in zip(x,ys)]
            return mp.fsum(wi*e**2 for wi,e in zip(w,residuals)),offset,amplitude,residuals,x

        grid=[lo*(hi/lo)**(mp.mpf(i)/160) for i in range(161)]
        vals=[profile(k)[0] for k in grid]
        middle=min(range(len(vals)),key=vals.__getitem__)
        require(0<middle<len(vals)-1,"independent minimum at bound")
        a,b=grid[middle-1],grid[middle+1]
        g=(mp.sqrt(5)-1)/2
        c,d=b-g*(b-a),a+g*(b-a)
        fc,fd=profile(c)[0],profile(d)[0]
        for _ in range(124):
            if fc<fd:
                b,d,fd=d,c,fc
                c=b-g*(b-a)
                fc=profile(c)[0]
            else:
                a,c,fc=c,d,fd
                d=a+g*(b-a)
                fd=profile(d)[0]
        k=(a+b)/2
        chi2,offset,amplitude,residuals,x=profile(k)
        jac=[(1,xi,-amplitude*ui*span*xi) for ui,xi in zip(u,x)]
        jtj=mp.matrix([[mp.fsum(wi*r[i]*r[j] for wi,r in zip(w,jac))
                        for j in range(3)] for i in range(3)])
        cov=jtj**-1
        target=chi2+mp.mpf("3.841458820694124")

        def endpoint(bound):
            sign=profile(bound)[0]-target
            if sign<0:
                return None
            a,b=bound,k
            for _ in range(100):
                t=(a+b)/2
                if profile(t)[0]>target:
                    a=t
                else:
                    b=t
            return (a+b)/(2*span)

        return {"p":[offset,amplitude,k/span],"errors":[mp.sqrt(cov[i,i]) for i in range(3)],
                "cov":[[cov[i,j] for j in range(3)] for i in range(3)],"interval":[endpoint(lo),endpoint(hi)],
                "res":residuals,"weighted":[e*mp.sqrt(wi) for e,wi in zip(residuals,w)],
                "chi2":chi2,"rmse":mp.sqrt(mp.fsum(r*r for r in residuals)/len(rows)),
                "dof":len(rows)-3}



def check_results(cases,out):
    import mpmath as mp
    require(out.get("outcome")=="passed" and len(out.get("cases",[]))==1,"incomplete fit")
    v=out["cases"][0]; case=cases[0]
    require(v["id"]==case["id"] and v["state"]=="ok","wrong result")
    with mp.workdps(65):
        data=[[mp.mpf(str(x)) for x in obs] for obs in case["observations"]]
        origin=data[0][0]; h=mp.mpf("1.345")
        ordinary=independent(case,65)
        def components(c,A,k):
            for t,y,s in data:
                t-=origin; x=mp.exp(-k*t); r=(c+A*x-y)/s
                yield r,(1/s,x/s,-A*t*x/s),-t*x/s,A*t*t*x/s
        def score(c,A,k):
            return [mp.fsum(max(-h,min(h,r))*j[i] for r,j,_,_ in components(c,A,k)) for i in range(3)]
        params=mp.findroot(score,tuple(ordinary["p"]),tol=mp.mpf("1e-45"),maxsteps=80)
        bread=mp.matrix(3); meat=mp.matrix(3); residual=[]; down=[]
        for i,(r,j,m,m2) in enumerate(components(*params)):
            residual.append(r)
            if abs(r)>h:down.append(i)
            psi=max(-h,min(h,r)); J=mp.matrix(j)
            if abs(r)<h:bread+=J*J.T
            meat+=psi**2*J*J.T
            bread[1,2]+=m*psi; bread[2,1]+=m*psi; bread[2,2]+=m2*psi
        V=(bread**-1)*meat*(bread**-1)*len(data)/(len(data)-3)
        se=mp.sqrt(V[2,2]); errors={}
        def check(name,one,two):
            require(len(one)==len(two),"length mismatch")
            err=mp.mpf(0)
            for x,y in zip(one,two):
                require(type(x) in (int,float,Decimal) and isfinite(x),"invalid diagnostic")
                z=abs(mp.mpf(str(x))-y); err=max(z,err)
                require(z<=mp.mpf("2e-7")*(1+abs(y)),name+" disagrees")
            errors[name]=mp.nstr(err,12)
        for name,p,res in (("robust",params,residual),("ordinary",ordinary["p"],ordinary["weighted"])):
            result=v[name]
            check(name,[result[k] for k in ("offset","amplitude","rate")],list(p))
            check(name+" residuals",result["standardized_residuals"],res)
            loss=mp.fsum((r*r/2 if abs(r)<=h else h*(abs(r)-h/2)) if name=="robust" else r*r/2 for r in res)
            check(name+" loss",[result["loss"]],[loss])
        check("rate_se",[v["robust"]["rate_sandwich_se"]],[se])
        check("rate_shift",[v["rate_shift"]],[params[2]-ordinary["p"][2]])
        require(v["robust"]["downweighted_indices"]==down,"wrong outlier flags")
        return {"scipy":out["scipy"],"cases":[{"id":case["id"],"reference_rate":mp.nstr(params[2],24),
                    "reference_standard_error":mp.nstr(se,24),"downweighted_indices":down,"errors":errors}]}
