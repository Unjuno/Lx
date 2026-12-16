"""Reliability of a bounded repairable degradation chain, with typed rates and results."""
import base64,json,re,struct
from decimal import Decimal as D
from fractions import Fraction as F
from hashlib import sha256
from io import BytesIO

MAX_BYTES=8192

def require(ok,msg):
    if not ok:raise ValueError(msg)

def rejected_constant(_):
    raise ValueError("nonfinite input")

def object_from_pairs(items):
    d={}
    for k,v in items:
        require(k not in d,"duplicate key")
        d[k]=v
    return d

def typed_rates(s):
    require(type(s) is str and 1<=len(s)<=500,"binary input size")
    b=base64.b64decode(s,validate=True)
    require(base64.b64encode(b).decode("ascii")==s and 12<=len(b)<=300 and b[:8]==b"\x93NUMPY\x01\x00",
            "only NPY v1.0")
    h=int.from_bytes(b[8:10],"little")
    require(16<=h<=192 and 10+h<=len(b) and (10+h)%16==0,"header size")
    m=re.fullmatch(rb"\{'descr': '<i2', 'fortran_order': False, 'shape': \(([2-6]), 2\), \} *\n",b[10:10+h])
    require(m is not None,"only C-order <i2 NPY with two columns")
    n=int(m[1])
    require(len(b)==10+h+4*n,"binary payload length")
    rows=tuple(struct.iter_unpack("<hh",b[10+h:]))
    for i,(u,v) in enumerate(rows):
        require(0<=u<=128 and (v==0 if i==0 else 1<=v<=128),"rate bounds or forbidden repair direction")
        if u:require(v<=4*u,"repair-to-progression bound")
    return b,rows

def read_workload(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,"input size")
    d=json.loads(raw,parse_float=D,parse_constant=rejected_constant,object_pairs_hook=object_from_pairs)
    require(type(d) is dict and set(d)=={"schema","cases"} and type(d["schema"]) is int and d["schema"]==1 and
            type(d["cases"]) is list and 1<=len(d["cases"])<=6,"invalid workload")
    ids=set();budget=0
    for c in d["cases"]:
        require(type(c) is dict and set(c)=={"id","horizon_hours","rates_npy_base64"},"case fields")
        i,t,s=[c[k] for k in ("id","horizon_hours","rates_npy_base64")]
        require(type(i) is str and re.fullmatch(r"[a-z0-9-]{1,32}",i) and i not in ids,"invalid id");ids.add(i)
        require(type(t) in (D,int) and 0<=t<=24 and (not t or t>=D("1e-8")),"horizon bound")
        _,r=typed_rates(s)
        require(F(t)*max(u+d for u,d in r)<=16*24,"rate-time product outside envelope")
        budget+=len(r)
    require(budget<=32,"combined state count")
    return d["cases"]

def solve(cases):
    import numpy as np
    import scipy
    from scipy.linalg import solve_banded
    rows=[]
    for c in cases:
        raw,shape=typed_rates(c["rates_npy_base64"])
        R=np.load(BytesIO(raw),allow_pickle=False,max_header_size=192)
        require(R.tolist()==[list(r) for r in shape],"typed decoder disagreement")
        U,Dn=R.T.astype(np.float64)/16
        n=len(U); t=float(c["horizon_hours"])
        base=dict(id=c["id"],status="failure-unreachable",input_npy_sha256=sha256(raw).hexdigest(),
                  output_npy_base64=None,output_npy_sha256=None,failure_probability=0.,survival_probability=1.,
                  mean_first_failure_hours=None)
        if np.any(U==0):rows.append(base);continue
        A=np.zeros((3,n));A[1]=U+Dn;A[0,1:]=-U[:-1];A[2,:-1]=-Dn[1:]
        m=float(solve_banded((1,1),A,np.ones(n))[0])
        if t:
            B=np.diag(-U-Dn)
            ii=np.arange(n-1)
            B[ii,ii+1]=B[ii+1,ii]=np.sqrt(U[:-1]*Dn[1:])
            z,V=np.linalg.eigh(B)
            require(bool(np.all(z<0)),"invalid transient eigenvalues")
            w=np.r_[1.,np.sqrt(np.cumprod(U[:-1]/Dn[1:]))]
            a=V[0,:]*(V.T@w)
            if -z[0]*t<=.5:
                failure_probability=-float(a@np.expm1(z*t))
            else:
                failure_probability=1-float(a@np.exp(z*t))
            require(-2e-10<=failure_probability<=1+2e-10,"nonphysical absorption")
            f=min(1.,max(0.,failure_probability))
        else:f=0.
        require(m>0 and np.isfinite(m),"invalid mean first failure")
        d=BytesIO()
        np.save(d,np.asarray([1-f,f,m],dtype="<f8"),allow_pickle=False)
        out=d.getvalue()
        base.update(status="solved",output_npy_base64=base64.b64encode(out).decode("ascii"),
                    output_npy_sha256=sha256(out).hexdigest(),
                    failure_probability=f,survival_probability=1-f,mean_first_failure_hours=m)
        rows.append(base)
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,numpy=np.__version__,
                kernel=[solve_banded.__module__+"."+solve_banded.__name__,"numpy.linalg.eigh"],cases=rows)
