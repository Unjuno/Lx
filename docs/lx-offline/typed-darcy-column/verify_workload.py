"""Independent typed NPY decoder and exact Fraction flow inversion."""
from ast import literal_eval
import base64
from fractions import Fraction as F
from hashlib import sha256
import struct

def decode(d,typ,expected_shape):
    binary=base64.b64decode(d,validate=True)
    if binary[:8]!=b"\x93NUMPY\x01\x00":raise ValueError("bad NPY signature")
    offset=10+struct.unpack_from("<H",binary,8)[0]
    header=literal_eval(binary[10:offset].decode("ascii"))
    if header!={"descr":typ,"fortran_order":False,"shape":expected_shape}:raise ValueError("bad typed shape/dtype")
    vals=[x[0] for x in struct.iter_unpack({"<i2":"<h","<f8":"<d"}[typ],binary[offset:])]
    n,m=(expected_shape if len(expected_shape)==2 else (expected_shape[0],1))
    if len(vals)!=n*m:raise ValueError("mismatch payload length")
    return binary,vals

def reference(edges,inflow,left,right):
    n=len(inflow)
    gaps=[i for i,c in enumerate(edges) if not c]
    if len(gaps)==2:
        i,j=gaps
        return ("closed-island-unbalanced" if sum(inflow[i:j]) else "closed-island-unanchored"),None,None
    q=[F(0)]
    for src in inflow:q.append(q[-1]+src)
    if not gaps:
        flow0=(F(left-right)-sum(v/c for v,c in zip(q,edges,strict=True)))/sum(F(1,c) for c in edges)
    else:flow0=-q[gaps[0]]
    flux=[v+flow0 for v in q]
    H=[F(left)]
    for j,(c,v) in enumerate(zip(edges,flux,strict=True)):
        if c:H.append(H[-1]-v/c)
        else:H.append(F(right)+sum(flux[k]/edges[k] for k in range(j+1,n+1)))
    if H[-1]!=right or any(flux[i+1]-flux[i]!=inflow[i] for i in range(n)):
        raise ValueError("oracle inconsistency")
    return "solved",H,flux

def check_results(cases,out):
    if out.get("kernel")!="scipy.linalg._basic.solve_banded" or out.get("outcome")!="passed":
        raise ValueError("wrong original kernel")
    answer=[]
    for c,g in zip(cases,out["cases"],strict=True):
        if c["id"]!=g["id"]:raise ValueError("wrong fixture")
        raw=base64.b64decode(c["hydraulic_npy_base64"],validate=True)
        off=10+struct.unpack_from("<H",raw,8)[0]
        n=(len(raw)-off)//4-1
        if (g["head_count"],g["flow_count"])!=(n+2,n+1):raise ValueError("wrong output counts")
        raw,v=decode(c["hydraulic_npy_base64"],"<i2",(n+1,2))
        if sha256(raw).hexdigest()!=g["input_npy_sha256"]:raise ValueError("wrong input bytes")
        E,R=v[::2],v[1:-1:2]
        status,H,Q=reference(E,R,c["left_mm"],c["right_mm"])
        if status!=g["status"]:raise ValueError("wrong conservation status")
        r=dict(id=c["id"],state=status,output_npy_sha256=g["output_npy_sha256"])
        if status!="solved":
            if g["output_npy_base64"] is not None or g["output_npy_sha256"] is not None:
                raise ValueError("underconstrained case returned a typed field")
        else:
            raw,values=decode(g["output_npy_base64"],"<f8",(2*n+3,))
            if sha256(raw).hexdigest()!=g["output_npy_sha256"]:raise ValueError("wrong output hash")
            heads=[F(x) for x in values[:n+2]];flow=[F(x) for x in values[n+2:]]
            error=max(abs(q-v) for q,v in zip(heads+flow,H+Q,strict=True))
            mass=max(abs(flow[j+1]-flow[j]-R[j]) for j in range(n))
            constit=max(abs(q-e*(a-b)) for q,e,a,b in zip(flow,E,heads[:-1],heads[1:],strict=True))
            if max(error,mass,constit)>F(1,10**7) or heads[0]!=c["left_mm"] or heads[-1]!=c["right_mm"]:
                raise ValueError("independent flow/conservation mismatch")
            r.update(max_error=float(error),mass_balance_error=float(mass),law_error=float(constit),
                     head_mm=list(map(str,H)),flux_ul_s=list(map(str,Q)))
        answer.append(r)
    return dict(cases=answer,scipy=out["scipy"],numpy=out["numpy"])
