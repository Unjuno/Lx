from decimal import Decimal
from math import isfinite

def require(ok,why):
    if not ok: raise ValueError(why)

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


def pooled_reference(case):
    import mpmath as m
    def demand(ok,why):
        if not ok: raise ValueError(why)
    with m.workdps(65):
        data=[[[m.mpf(str(x)) for x in row] for row in s["observations"]] for s in case["series"]]
        span=max(s[-1][0]-s[0][0] for s in data)
        groups=[([(t-s[0][0])/span for t,_,_ in s],[y for _,y,_ in s],[1/d**2 for _,_,d in s]) for s in data]
        lo,hi=map(lambda x:m.mpf(str(x)),case["decay_span_bounds"])
        def profile(k):
            q=0; rows=[]
            for u,y,w in groups:
                x=[m.exp(-k*t) for t in u]; sw=m.fsum(w)
                xm=m.fsum(wi*xi for wi,xi in zip(w,x))/sw
                ym=m.fsum(wi*yi for wi,yi in zip(w,y))/sw
                amp=m.fsum(wi*(xi-xm)*(yi-ym) for wi,xi,yi in zip(w,x,y))/m.fsum(wi*(xi-xm)**2 for wi,xi in zip(w,x))
                c=ym-amp*xm
                residual=[c+amp*xi-yi for xi,yi in zip(x,y)]
                q+=m.fsum(wi*e**2 for wi,e in zip(w,residual))
                rows.append((c,amp,residual,x))
            return q,rows
        g=(m.sqrt(5)-1)/2
        grid=[lo*(hi/lo)**(m.mpf(i)/160) for i in range(161)]
        i=min(range(len(grid)),key=lambda j:profile(grid[j])[0])
        demand(0<i<160,"reference minimum at boundary")
        a,b=grid[i-1],grid[i+1]
        c,d=b-g*(b-a),a+g*(b-a)
        fc,fd=profile(c)[0],profile(d)[0]
        for _ in range(110):
            if fc<fd:
                b,d,fd=d,c,fc; c=b-g*(b-a); fc=profile(c)[0]
            else:
                a,c,fc=c,d,fd; d=a+g*(b-a); fd=profile(d)[0]
        k=(a+b)/2; q,rows=profile(k); cutoff=q+m.mpf("3.841458820694124")
        def bound(edge):
            if profile(edge)[0]<cutoff: return None
            a,b=edge,k
            for _ in range(100):
                mid=(a+b)/2
                if profile(mid)[0]>cutoff: a=mid
                else: b=mid
            return (a+b)/(2*span)
        dim=2*len(groups)+1
        info=m.matrix(dim)
        for j,((u,_,w),(_,amp,_,x)) in enumerate(zip(groups,rows)):
            for ui,wi,xi in zip(u,w,x):
                z=m.matrix(dim,1); z[2*j]=1; z[2*j+1]=xi; z[dim-1,0]=-amp*ui*span*xi
                info+=wi*z*z.T
        cov=info**-1
        return q,k/span,[bound(lo),bound(hi)]

def check_results(cases,out):
    import mpmath as m
    require(out.get("outcome")=="passed" and len(out.get("cases",[]))==1,"incomplete")
    case=cases[0]; row=out["cases"][0]
    require(row.get("id")==case["id"] and row.get("state")=="ok","wrong case")
    with m.workdps(65):
        fits=row["separate"]
        require(len(fits)==len(case["series"]),"sensor count")
        smax=max(s["observations"][-1][0]-s["observations"][0][0] for s in case["series"])
        qi,rate,interval=pooled_reference(case)
        separate=0; weak=any(i is None for i in interval)
        worst=m.mpf(0)
        def check(v,ref):
            nonlocal worst
            if ref is None:
                require(v is None,"unresolved endpoint expected")
                return
            require(type(v) in (int,float,Decimal) and isfinite(v),"invalid number")
            e=abs(m.mpf(str(v))-ref)
            worst=max(worst,e)
            require(e<=m.mpf("2e-8")*(1+abs(ref)),"independent mismatch")
        for i,(s,fit) in enumerate(zip(case["series"],fits)):
            span=s["observations"][-1][0]-s["observations"][0][0]
            ref=independent(dict(s,decay_span_bounds=[v*span/smax for v in case["decay_span_bounds"]]),65)
            require(fit["state"]=="ok" and fit["id"]==s["id"],"unverified separate estimate")
            for key,value in zip(("offset","amplitude","rate"),ref["p"]): check(fit[key],value)
            check(fit["rate_se"],ref["errors"][2])
            check(fit["chi2"],ref["chi2"]); separate+=ref["chi2"]
            require(len(fit["profile95_rate"])==2,"separate interval shape")
            for x,y in zip(fit["profile95_rate"],ref["interval"]): check(x,y)
            weak |= any(x is None for x in ref["interval"])
        df=len(fits)-1
        delta=max(m.mpf(0),qi-separate)
        p=m.erfc(m.sqrt(delta/2)) if df==1 else m.exp(-delta/2)
        decision="inconclusive" if weak else "incompatible" if p<m.mpf(".05") else "not-rejected"
        require(row["decision"]==decision and row["extra_parameters"]==df,"wrong decision")
        if not weak:
            check(row["delta_chi2"],delta)
            check(row["p_value"],p)
        else:
            require(row["p_value"] is None and row["delta_chi2"] is None,"unresolved test leaked")
        if decision=="not-rejected":
            check(row["pooled"]["shared_decay_rate"],rate)
            require(len(row["pooled"]["profile95_rate"])==2,"pooled interval shape")
            for x,y in zip(row["pooled"]["profile95_rate"],interval):check(x,y)
        else:
            require(row["pooled"] is None,"pooled confidence interval leaked")
        return {"scipy":out["scipy"],"cases":[{"id":case["id"],"decision":decision,
                    "reference_delta_chi2":m.nstr(delta,24),"reference_p":m.nstr(p,20),
                    "max_abs_error":m.nstr(worst,13)}]}
