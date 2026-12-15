#!/usr/bin/env python3
"""Pure Fraction characteristic polynomials and bisection; no eigensolver imports."""
import ast
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import sys

TOL=D("2e-12")
def sha(s):return hashlib.sha256(s).hexdigest()
def cases(raw):
    s,=[x for x in ast.parse(raw).body if isinstance(x,ast.Assign)
        and any(getattr(t,"id",None)=="CASES" for t in x.targets)]
    return ast.literal_eval(s.value)
def mul(a,b):
    return [[sum((x*y for x,y in zip(row,col,strict=True)),F(0))
             for col in zip(*b,strict=True)] for row in a]
def char(a):
    n=len(a)
    p=[[F(int(i==j)) for j in range(n)] for i in range(n)]
    traces=[]
    for k in range(1,n+1):
        p=mul(p,a); traces.append(sum(p[i][i] for i in range(n)))
    co=[F(1)]
    for j in range(1,n+1):
        co.append(-sum((co[j-i]*traces[i-1] for i in range(1,j+1)),F(0))/j)
    assert all(x.denominator==1 for x in co)
    return co
def value(c,x):
    y=F(0)
    for a in c:y=y*x+a
    return y
def isol(a):
    co=char(a)
    r=max(sum(abs(v) for v in row) for row in a)+1
    # Gershgorin puts all n eigenvalues in [-r,r]; use disjoint exact sign brackets.
    grid=[F(i,16) for i in range(-16*r,16*r+1)]
    roots=[]
    for lo,hi in zip(grid,grid[1:]):
        y,z=value(co,lo),value(co,hi)
        if y==0:roots.append(lo);continue
        if sign(y)*sign(z)>=0:continue
        for _ in range(180):
            mid=(lo+hi)/2
            q=value(co,mid)
            if q==0:lo=hi=mid;break
            if sign(q)==sign(y):lo=mid;y=q
            else:hi=mid
        roots.append((lo+hi)/2)
    if value(co,grid[-1])==0: roots.append(grid[-1])
    assert len(roots)==len(a)==len(set(roots)),(co,roots)
    return [int(c) for c in co],[D(r.numerator)/D(r.denominator) for r in sorted(roots)]
def sign(q):return (q>0)-(q<0)
def fd(v):
    assert type(v) is float and math.isfinite(v),v
    return D.from_float(v)

def main():
    src=Path(sys.argv[1]).read_bytes()
    found=cases(src)
    assert [n for n,_ in found]==["legacy-doc-4","legacy-integer-2"]
    with localcontext() as ctx:
        ctx.prec=78
        expected={}
        for label,a in found:
            assert all(len(r)==len(a) for r in a) and tuple(zip(*a))==a
            expected[label]=isol(a)
        assert expected["legacy-integer-2"][0]==[1,-8,3]
        closed=[D(4)-D(13).sqrt(),D(4)+D(13).sqrt()]
        assert max(abs(q-r) for q,r in zip(expected["legacy-integer-2"][1],closed,strict=True))<D("1e-50")
        if len(sys.argv)==2:
            print(json.dumps({k:{"monic_char_coefficients":co,"expected":list(map(str,w))}
                  for k,(co,w) in expected.items()},sort_keys=True));return

        f=Path(sys.argv[2]);r=json.loads(f.read_bytes())
        assert r["guest_starts"]==1 and r["exit_code"]==0 and r["termination"] is None
        # Authorize only the observed unsupported sparse-input deprecation, not arbitrary stderr.
        assert r["stderr_bytes"]==len(r["stderr"].encode())==248
        assert sha(r["stderr"].encode())==r["stderr_sha256"]=="f435d53ab1df1ecf0697f68f0baca1ac796877f47c5db5e163c6afe137c013eb"
        assert r["stderr"].count("\n")==1 and ":31: DeprecationWarning:" in r["stderr"]
        assert src.splitlines()[30].strip()==b"eigh(bad)"
        assert sha(src)==r["source_sha256"] and sha(r["stdout"].encode())==r["stdout_sha256"]
        assert len(r["stdout"].encode())==r["stdout_bytes"]<=4000
        assert r["fuel_used"]<=r["fuel_cap"]==650000000
        u=json.loads(r["stdout"])
        assert u["scipy"]=="1.18.1" and u["numpy"]=="2.5.4" and u["native_lapack"]=="built-in"
        assert u["standard_real_dense"] is True
        rejects=u["rejected"]
        assert rejects.keys()=={"nonsquare","sparse_csc","nonfinite"}
        assert all(x["type"]=="ValueError" and x["message"] for x in rejects.values())
        rows=[]
        for (label,a),actual in zip(found,u["rows"],strict=True):
            n=len(a);co,known=expected[label]
            assert label==actual["id"] and actual["w_dtype"]==actual["v_dtype"]=="float64"
            w=tuple(map(fd,actual["w"]));v=tuple(tuple(map(fd,r)) for r in actual["v"])
            assert len(w)==len(v)==n and all(len(row)==n for row in v) and sorted(w)==list(w)
            ev=max(abs(p-q) for p,q in zip(w,known,strict=True))
            residual=max(abs(sum(D(a[i][k])*v[k][j] for k in range(n))-w[j]*v[i][j])
                         for i in range(n) for j in range(n))
            orth=max(abs(sum(v[k][i]*v[k][j] for k in range(n))-D(int(i==j)))
                     for i in range(n) for j in range(n))
            assert max(ev,residual,orth)<=TOL,(label,ev,residual,orth)
            rows.append({"id":label,"a":a,"reported":actual["w"],"monic_char_coefficients":co,
                         "oracle_approx":[float(t) for t in known],"eigenvalue_max_abs":float(ev),
                         "av_vlambda_max_abs":float(residual),"vtv_minus_eye_max_abs":float(orth)})
        print(json.dumps({"receipt_sha256":sha(f.read_bytes()),"tolerance_max_element_abs":float(TOL),
                          "oracle":"exact Fraction characteristic polynomials and isolated roots; Decimal78 matrix checks",
                          "rows":rows,"unsupported_fixed_inputs":rejects,
                          "original_strict_no_stderr_gate_pass":False,"only_warning":"sparse negative object-dtype DeprecationWarning"},sort_keys=True,separators=(",",":")))

if __name__=="__main__":
    main()
