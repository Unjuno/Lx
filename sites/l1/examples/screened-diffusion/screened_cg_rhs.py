"""Bounded, named-input L1 solve for the same fixed screened-diffusion operator."""
from hashlib import sha256
import json
from math import isfinite, sqrt
import os
import numpy as np

MAX_CELLS, MAX_STEPS, MAX_HEADER = 9216, 64, 512
MIN_SIDE, MAX_SIDE = 8, 128
STOP, TRUE_LIMIT = 5e-10, 1e-9
SCHEMA = "lx.screened-diffusion/v1"


def unique_pairs(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate key")
        out[k] = v
    return out


def shape_bounds(rows,cols):
    if (type(rows) is not int or type(cols) is not int or
        not MIN_SIDE <= rows <= MAX_SIDE or not MIN_SIDE <= cols <= MAX_SIDE or
        rows*cols > MAX_CELLS):
        raise ValueError("grid outside bounded shape")


def parse_grid(raw):
    if not 1 <= len(raw) <= MAX_HEADER:
        raise ValueError("grid schema size out of range")
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs)
    if type(obj) is not dict or set(obj) != {"schema","rows","cols","rhs_sha256"}:
        raise ValueError("wrong grid schema fields")
    if obj["schema"] != SCHEMA:
        raise ValueError("unknown grid schema")
    rows, cols = obj["rows"], obj["cols"]
    shape_bounds(rows,cols)
    sha = obj["rhs_sha256"]
    if type(sha) is not str or len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
        raise ValueError("invalid expected RHS SHA-256")
    return rows, cols, sha


def dot(x,y):
    return float(np.dot(x.ravel(),y.ravel()))


def apply(x, out, scratch):
    # (I + 3 L)x, using a five-point stencil with zero Dirichlet boundary.
    np.multiply(x,13.0,out=out)
    for target,shift in ((np.s_[:-1,:],np.s_[1:,:]),(np.s_[1:,:],np.s_[:-1,:]),
                         (np.s_[:,:-1],np.s_[:,1:]),(np.s_[:,1:],np.s_[:,:-1])):
        np.multiply(x[shift],3.0,out=scratch[target])
        np.subtract(out[target],scratch[target],out=out[target])


def solve(rhs):
    x=np.zeros_like(rhs)
    r=rhs.copy()
    p=r.copy()
    ap=np.empty_like(rhs)
    scratch=np.empty_like(rhs)
    initial=rr=dot(r,r)
    if not isfinite(initial) or initial<=0:
        raise ValueError("invalid fixed right hand side")
    for step in range(1,MAX_STEPS+1):
        apply(p,ap,scratch)
        denominator=dot(p,ap)
        if not isfinite(denominator) or denominator<=0:
            raise ArithmeticError("non-positive or non-finite CG curvature")
        alpha=rr/denominator
        np.multiply(p,alpha,out=scratch); np.add(x,scratch,out=x)
        np.multiply(ap,alpha,out=scratch); np.subtract(r,scratch,out=r)
        new=dot(r,r)
        if not isfinite(new) or new<0:
            raise ArithmeticError("non-finite CG residual")
        if sqrt(new/initial)<=STOP:
            break
        np.multiply(p,new/rr,out=p); np.add(r,p,out=p)
        rr=new
    else:
        raise ArithmeticError("CG did not meet tolerance within 64 steps")
    apply(x,ap,scratch)
    np.subtract(rhs,ap,out=scratch)
    actual=sqrt(dot(scratch,scratch)/initial)
    if not isfinite(actual) or actual>TRUE_LIMIT:
        raise ArithmeticError("independently recomputed residual is too large")
    return x,step,actual


def solve_input(rows, cols, expected_sha, raw):
    shape_bounds(rows,cols)
    if len(raw) != rows*cols*8 or sha256(raw).hexdigest() != expected_sha:
        raise ValueError("RHS length or SHA-256 mismatch")
    rhs = np.frombuffer(raw, dtype="<f8").reshape(rows,cols)
    if not np.isfinite(rhs).all():
        raise ValueError("RHS contains non-finite values")
    scale = float(np.max(np.abs(rhs)))
    if scale == 0:
        result = np.zeros_like(rhs)
        steps = 0
        residual = 0.0
    else:
        if not 1e-100 <= scale <= 1e100:
            raise ValueError("RHS scale outside supported range")
        scaled = rhs / scale
        result, steps, _ = solve(scaled)
        np.multiply(result,scale,out=result)
        normalized = result / scale
        work = np.empty_like(result)
        scratch = np.empty_like(result)
        apply(normalized,work,scratch)
        np.subtract(scaled,work,out=scratch)
        residual = sqrt(dot(scratch,scratch)/dot(scaled,scaled))
        if not isfinite(residual) or residual > TRUE_LIMIT or not np.isfinite(result).all():
            raise ArithmeticError("exported solution fails residual or finiteness check")
    data = result.astype("<f8",copy=False).tobytes(order="C")
    receipt = {"schema":SCHEMA,"grid":[rows,cols],"unknowns":rows*cols,"steps":steps,
               "step_limit":MAX_STEPS,"relative_residual":residual,"rhs_sha256":expected_sha,
               "solution_bytes":len(data),"solution_sha256":sha256(data).hexdigest()}
    return data, receipt


def main():
    raw_fds = os.environ.get("L1_OUTPUT_FDS","")
    if not 1 <= len(raw_fds) <= MAX_HEADER:
        raise ValueError("missing named solution output")
    fds = json.loads(raw_fds, object_pairs_hook=unique_pairs)
    if (type(fds) is not dict or set(fds) != {"solution"} or
        type(fds["solution"]) is not int or fds["solution"]<3):
        raise ValueError("invalid named solution output")
    with open("/work/input-grid.bin","rb") as f:
        rows,cols,expected = parse_grid(f.read(MAX_HEADER+1))
    with open("/work/input-rhs.bin","rb") as f:
        raw = f.read(rows*cols*8+1)
    data, receipt = solve_input(rows,cols,expected,raw)
    view = memoryview(data)
    for start in range(0,len(data),32768):
        part = view[start:start+32768]
        if os.write(fds["solution"],part)!=len(part):
            raise OSError("short named-output write")
    print(json.dumps(receipt,sort_keys=True,separators=(",",":"),allow_nan=False))


if __name__=="__main__":
    main()
