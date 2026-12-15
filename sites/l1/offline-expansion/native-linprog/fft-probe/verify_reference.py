#!/usr/bin/env python3
"""Independent O(n^2) direct Fourier sums, 80 decimal places; no SciPy or FFT calls."""
import ast
from decimal import Decimal as D, localcontext
import hashlib
import json
import math
from pathlib import Path
import sys

PI = D("3.1415926535897932384626433832795028841971693993751058209749445923078164062862089986")
TOL = D("2e-12")

def as_d(v):
    assert type(v) in (float, int) and math.isfinite(v)
    return D.from_float(v) if isinstance(v,float) else D(v)

def turn_exp(k,n):
    k %= n
    if 2*k>n:
        k-=n
    if k==0:
        return D(1),D(0)
    if 2*abs(k)==n:
        return D(-1),D(0)
    a=2*PI*D(k)/D(n)
    if 4*abs(k)==n:
        return D(0),D(1 if k>0 else -1)
    t=a*a
    term_c=D(1)
    term_s=a
    c,s=term_c,term_s
    for j in range(1,101):
        term_c*=(-t)/D((2*j-1)*(2*j))
        term_s*=(-t)/D((2*j)*(2*j+1))
        c+=term_c;s+=term_s
        if max(abs(term_c),abs(term_s)) < D("1e-78"):
            return c,s
    raise AssertionError("Taylor series did not converge")

def dft(src,inverse=False):
    n=len(src)
    sign=1 if inverse else -1
    scale=D(n) if inverse else D(1)
    result=[]
    for k in range(n):
        r=i=D(0)
        for j,(real,imag) in enumerate(src):
            c,s=turn_exp(sign*k*j,n)
            r+=real*c-imag*s
            i+=real*s+imag*c
        result.append((r/scale,i/scale))
    return result

def as_pairs(row):
    return [tuple(as_d(x) for x in z) for z in row]

def direct_real_inverse(h,n):
    full=h+[(h[n-k][0],-h[n-k][1]) for k in range(len(h),n)]
    assert len(full)==n
    y=dft(full,True)
    assert max(abs(i) for _,i in y)<D("1e-70")
    return [r for r,_ in y]

def maxerror(got,want):
    assert isinstance(got,list) and len(got)==len(want)
    errs=[]
    for g,w in zip(got,want,strict=True):
        if isinstance(w,tuple):
            assert isinstance(g,list) and len(g)==2
            x,y=map(as_d,g)
            errs.append(((x-w[0])**2+(y-w[1])**2).sqrt())
        else:
            errs.append(abs(as_d(g)-w))
    return max(errs)

def analytic_guard():
    zero=D(0);one=D(1)
    impulse=[(one,zero)]+[(zero,zero)]*6
    assert dft(impulse)==[(one,zero)]*7
    assert dft([(one,zero)]*8,True)[0]==(one,zero)
    assert dft([(one,zero),(zero,zero),(zero,zero),(zero,zero)])==[(one,zero)]*4
    assert turn_exp(1,4)==(zero,one) and turn_exp(-1,4)==(zero,-one)
    assert direct_real_inverse([(D(8),zero)]+[(zero,zero)]*4,8)==[one]*8
    good=[1.0,2.0];want=[one,D(2)]
    assert maxerror(good,want)==0 and maxerror([1.0,2.001],want)>TOL
    try:
        maxerror([1.0],want)
    except AssertionError:
        pass
    else:
        raise AssertionError("truncated captured data accepted")

def canonical_inputs(path):
    code=ast.parse(path.read_bytes())
    wanted={"COMPLEX7","REAL8","HALF8"}
    found={}
    for row in code.body:
        if isinstance(row,ast.Assign) and len(row.targets)==1 and isinstance(row.targets[0],ast.Name):
            n=row.targets[0].id
            if n in wanted:
                assert n not in found
                found[n]=ast.literal_eval(row.value)
    assert found.keys()==wanted
    return found

def main():
    with localcontext() as ctx:
        ctx.prec=80
        analytic_guard()
        if sys.argv[1:]==["--selfcheck"]:
            print("Independent precision/shape negative and analytic controls PASS")
            return
        source,receipt=map(Path,sys.argv[1:])
        fixture=canonical_inputs(source)
        r=json.loads(receipt.read_text())
        u=json.loads(r["stdout"])
        assert r["exit_code"]==0 and r["termination"] is None and r["stderr"]==""
        assert r["stdout_bytes"]==len(r["stdout"].encode())<=4000
        assert hashlib.sha256(r["stdout"].encode()).hexdigest()==r["stdout_sha256"]
        assert hashlib.sha256(source.read_bytes()).hexdigest()==r["source_sha256"]
        assert r["fuel_used"]<=650_000_000 and r["guest_starts"]==1
        assert u["backend"]=="built-in" and u["scipy"]=="1.18.1" and u["numpy"]=="2.5.4"
        assert u["norm"]=="backward" and u["workers"]==1
        c7=as_pairs(fixture["COMPLEX7"])
        assert len(c7)==7
        want=[("c7", 7, dft(c7), dft(c7,True), c7)]
        for n in (8,7):
            z=[as_d(x) for x in fixture["REAL8"][:n]]
            h=as_pairs(fixture["HALF8"][:n//2+1])
            want.append(("r"+str(n), n, dft([(x,D(0)) for x in z])[:n//2+1], direct_real_inverse(h,n), z))
        assert len(u["rows"])==len(want)
        results=[]
        for w,a in zip(want,u["rows"],strict=True):
            key,n,f,i,rt=w
            assert a.keys()=={"id","n","forward","inverse","roundtrip"} and a["id"]==key and a["n"]==n
            e=[maxerror(a[k],v) for k,v in (("forward",f),("inverse",i),("roundtrip",rt))]
            assert max(e)<=TOL,(key,e,TOL)
            results.append({"case":key,"n":n,"forward_max_abs":float(e[0]),
                            "independent_inverse_max_abs":float(e[1]),"roundtrip_max_abs":float(e[2])})
        print(json.dumps({"oracle":"80-decimal direct DFT, no FFT dependency","absolute_tolerance":float(TOL),
                          "receipt_sha256":hashlib.sha256(receipt.read_bytes()).hexdigest(),
                          "comparisons":results},sort_keys=True,separators=(",",":")))

if __name__=="__main__":
    main()
