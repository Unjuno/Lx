"""Independent multiprecision least-squares and uncertainty reference."""
from decimal import Decimal
from math import isfinite

KEYS=("offset","amplitude","decay_rate")


def require(ok,why):
    if not ok:
        raise ValueError(why)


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


def check_results(cases,output):
    import mpmath as mp
    require(type(output) is dict and output.get("schema")==1 and output.get("outcome")=="passed"
            and output.get("optimizer")=="SciPy LAPACK gelsy + SciPy Brent (native _zeros)"
            and type(output.get("scipy")) is str and type(output.get("cases")) is list
            and len(output["cases"])==len(cases)==1,"incomplete fit result")
    observed=output["cases"][0]
    require(type(observed) is dict and observed.get("state")=="ok" and observed.get("id")==cases[0]["id"],
            "wrong fit result")
    with mp.workdps(80):
        ref=independent(cases[0],80)
        ref2=independent(cases[0],55)
        require(max(abs(a-b) for a,b in zip(ref["p"],ref2["p"]))<=mp.mpf("1e-22"),
                "independent reference does not stabilize")
        worst={}

        def number(x):
            require(type(x) in (int,float,Decimal) and isfinite(x),"invalid number")
            return mp.mpf(str(x))

        def checks(label,actual,expected,atol,rtol):
            require(type(actual) is list and len(actual)==len(expected),label+" shape mismatch")
            error=mp.mpf(0)
            for x,y in zip(actual,expected):
                if y is None:
                    require(x is None,label+" cutoff mismatch")
                    continue
                e=abs(number(x)-y)
                require(e<=mp.mpf(atol)+mp.mpf(rtol)*abs(y),label+" reference mismatch")
                error=max(error,e)
            worst[label]=mp.nstr(error,15)

        for name,target in (("parameters","p"),("local_standard_errors","errors")):
            require(type(observed.get(name)) is dict and set(observed[name])==set(KEYS),name+" keys")
            checks(name,[observed[name][k] for k in KEYS],ref[target],"2e-10","2e-8")
        checks("profile95_rate",observed.get("profile95_rate"),ref["interval"],"2e-10","2e-8")
        m=observed.get("covariance")
        require(type(m) is list and len(m)==3 and all(type(row) is list and len(row)==3 for row in m),
                "covariance shape mismatch")
        checks("covariance",[v for row in m for v in row],[v for row in ref["cov"] for v in row],"1e-10","5e-8")
        checks("residuals",observed.get("residuals"),ref["res"],"2e-8","2e-8")
        checks("weighted_residuals",observed.get("weighted_residuals"),ref["weighted"],"1e-7","2e-8")
        checks("metrics",[observed.get(k) for k in ("chi2","reduced_chi2","rmse")],
               [ref["chi2"],ref["chi2"]/ref["dof"],ref["rmse"]],"2e-9","2e-8")
        require(type(observed.get("dof")) is int and observed["dof"]==ref["dof"]
                and type(observed.get("profile_evaluations")) is int and 0<observed["profile_evaluations"]<=220,
                "invalid fit diagnostics")
        return {"scipy":output["scipy"],"reference":"mpmath weighted covariance ratio, golden section and bisection",
                "cases":[{"id":cases[0]["id"],"observations":len(cases[0]["observations"]),
                          "worst_absolute_errors":worst,"rate_reference":mp.nstr(ref["p"][2],25),
                          "profile95_rate_reference":[None if x is None else mp.nstr(x,25) for x in ref["interval"]]}]}
