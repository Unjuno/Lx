#!/usr/bin/env python3
"""Pack bounded sparse LX JSON for stdin, or independently verify C API stdout."""
import argparse
from fractions import Fraction as Q
import hashlib
import importlib.util
import json
from pathlib import Path
import struct

root=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location("lx_highs_certificate",root/"lx-job"/"verify_result.py")
cert=importlib.util.module_from_spec(spec)
spec.loader.exec_module(cert)
MAX_WIRE=84+64*16+64*12+512*12
VERSION="lx.highs.c-api.job.v1"

def pack(raw):
    model=cert.load_model(raw)
    n,m=len(model["objective"]),len(model["rows"])
    entries=sorted((col,row,value) for row,col,value in model["entries"])
    out=bytearray(struct.pack("<4s4I",b"LXH1",n,m,len(entries),0))
    out.extend(hashlib.sha256(raw).hexdigest().encode("ascii"))
    for col in zip(model["objective"],model["lower"],model["upper"],model["integrality"]):
        out.extend(struct.pack("<4i",*col))
    for lo,hi in model["rows"]:
        bits=int(lo is not None)|2*int(hi is not None)
        out.extend(struct.pack("<Iii",bits,lo or 0,hi or 0))
    for row in entries:
        out.extend(struct.pack("<IIi",*row))
    cert.guard(len(out)<=MAX_WIRE,"wire_capacity")
    return bytes(out)

def verify(raw,result,proof=None):
    m=cert.load_model(raw)
    digest=hashlib.sha256(raw).hexdigest()
    rows,cols=len(m["rows"]),len(m["objective"])
    cert.guard(cert.shape(result,"schema backend highs problem_sha256 shape nnz model_status objective x")
        and (result["schema"],result["backend"],result["highs"],result["problem_sha256"])==
            (VERSION,"highs.c_api","1.12.0",digest)
        and type(result["shape"]) is list and all(type(a) is int for a in result["shape"])
        and result["shape"]==[rows,cols]
        and type(result["nnz"]) is int and result["nnz"]==len(m["entries"])
        and type(result["model_status"]) is int and result["model_status"] in (7,8),"c_result_identity")
    lower=cert.check_proof(m,proof,digest) if proof is not None else None
    report={"problem_sha256":digest,"feasible":False,"optimal":False,"infeasible":False}
    if result["model_status"]==8:
        cert.guard(result["x"] is None and result["objective"] is None,"infeasible_payload")
        cert.guard(proof is None or lower is None,"infeasible_claim_conflicts_with_certificate")
        report["infeasible"]=proof is not None
        return report
    cert.guard(type(result["x"]) is list and len(result["x"])==cols,"primal_shape")
    x=list(map(cert.exact_number,result["x"]))
    rounded=[Q(round(z)) if kind else z for z,kind in zip(x,m["integrality"])]
    cert.guard(all(abs(a-b)<=cert.EPS for a,b in zip(x,rounded)),"primal_integrality")
    stated=cert.exact_number(result["objective"])
    for v in (x,rounded):
        cert.guard(all(lo-cert.EPS<=z<=hi+cert.EPS for z,lo,hi in
                       zip(v,m["lower"],m["upper"])),"variable_bound")
        lhs=[Q(0)]*rows
        for i,j,a in m["entries"]:
            lhs[i]+=a*v[j]
        cert.guard(all((lo is None or lo-cert.EPS<=z) and (hi is None or z<=hi+cert.EPS)
                       for z,(lo,hi) in zip(lhs,m["rows"])),"row_bound")
        obj=sum(a*z for a,z in zip(m["objective"],v))
        cert.guard(abs(obj-stated)<=cert.EPS,"objective_mismatch")
    report.update(feasible=True,objective=str(obj))
    if proof is not None:
        cert.guard(lower is not None and obj>=lower-cert.EPS,"primal_conflicts_with_certificate")
        report.update(certified_lower_bound=str(lower),optimal=obj<=lower+cert.EPS)
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("model",type=Path)
    p.add_argument("--stdout",type=Path)
    p.add_argument("--certificate",type=Path)
    a=p.parse_args()
    with a.model.open("rb") as f:
        raw=f.read(32769)
    if a.stdout is None:
        cert.guard(a.certificate is None,"certificate_requires_result")
        import sys
        sys.stdout.buffer.write(pack(raw))
    else:
        proof=cert.parse(a.certificate,cert.MAX_PROOF_BYTES) if a.certificate else None
        print(json.dumps(verify(raw,cert.parse(a.stdout,3501),proof),sort_keys=True))

if __name__=="__main__":
    main()
