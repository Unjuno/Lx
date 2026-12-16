"""Independently check LX HiGHS output. Standard library only; no solver calls."""
import argparse
from decimal import Decimal
from fractions import Fraction as Q
import hashlib
import importlib.util
from itertools import product
import json
from pathlib import Path
import re
import sys

# Use only the checked-in parser beside this verifier, not one on PYTHONPATH.
parser_spec = importlib.util.spec_from_file_location("lx_highs_job",Path(__file__).with_name("job.py"))
api = importlib.util.module_from_spec(parser_spec)
parser_spec.loader.exec_module(api)
NATIVE, TARGET_SCIPY, guard, bad_constant, unique, shape, integer, load_model = (
    getattr(api,name) for name in ("NATIVE","TARGET_SCIPY","guard","bad_constant","unique","shape","integer","load_model"))

EPS = Q(1, 10_000_000)
MAX_PROOF_BYTES = 131072
MAX_BRANCHES = 128
RATIONAL = re.compile(r"-?[0-9]{1,12}(?:/[1-9][0-9]{0,11})?\Z")


def parse(path, limit):
    if str(path) == "-":
        raw=sys.stdin.buffer.read(limit+1)
    else:
        with path.open("rb") as f:
            raw=f.read(limit+1)
    guard(0 < len(raw) <= limit, "record_size")
    return json.loads(raw.decode("utf-8"), parse_float=Decimal, object_pairs_hook=unique,
                      parse_constant=bad_constant)


def exact_number(x):
    if type(x) is int:
        guard(abs(x) <= 10**19, "numeric_magnitude")
        return Q(x)
    guard(type(x) is Decimal and x.is_finite() and abs(x) <= 10**19 and
          -100 <= x.as_tuple().exponent <= 20, "invalid_result_number")
    return Q(x)


def rational(txt):
    guard(type(txt) is str and RATIONAL.fullmatch(txt), "invalid_proof_fraction")
    return Q(txt)


def dual_bound(model, coeff, lo, hi, multipliers):
    """Multiply row lower bounds by p>=0 and upper bounds by p<=0."""
    rows = model["rows"]
    guard(type(multipliers) is list and len(multipliers) == len(rows), "proof_row_count")
    p = list(map(rational, multipliers))
    b = Q(0)
    for (l, u), x in zip(rows, p):
        if x == 0:
            continue
        limit = l if x > 0 else u
        guard(limit is not None, "invalid_dual_sign")
        b += x*limit
    residual = list(map(Q,coeff))
    for i,j,value in model["entries"]:
        residual[j] -= p[i]*value
    return b + sum(min(w*a, w*z) for w,a,z in zip(residual,lo,hi))


def check_proof(model, proof, digest):
    guard(type(proof) is dict and proof.get("problem_sha256")==digest and
          proof.get("schema")=="lx.highs.certificate.v1", "proof_identity")
    lo, hi, c = (model[k] for k in ("lower", "upper", "objective"))
    kind = proof.get("kind")
    if kind in ("global_dual", "infeasible"):
        guard(shape(proof,"schema problem_sha256 kind multipliers"), "proof_schema")
        coeff = [0]*len(c) if kind=="infeasible" else c
        b = dual_bound(model, coeff, lo, hi, proof["multipliers"])
        if kind=="infeasible":
            guard(b>0,"infeasibility_unproved")
            return None
        return b
    guard(kind=="integer_cover" and shape(proof,"schema problem_sha256 kind branched_columns leaves"),
          "unknown_proof")
    cols, leaves = proof["branched_columns"], proof["leaves"]
    guard(type(cols) is list and 1 <= len(cols) <= 8 and
          all(type(j) is int and 0 <= j < len(c) and model["integrality"][j]==1 for j in cols)
          and cols==sorted(set(cols)), "bad_branch_columns")
    guard(type(leaves) is list and 1 <= len(leaves) <= MAX_BRANCHES, "bad_leaves")
    count=1
    for j in cols:
        count*=hi[j]-lo[j]+1
        guard(count <= MAX_BRANCHES, "proof_too_many_branches")
    boxes = set(product(*(range(lo[j],hi[j]+1) for j in cols)))
    guard(len(leaves)==len(boxes), "incomplete_integer_cover")
    finite=[]
    for leaf in leaves:
        guard(shape(leaf,"values kind multipliers"), "bad_leaf")
        vals=leaf["values"]
        guard(type(vals) is list and len(vals)==len(cols) and all(integer(v) for v in vals) and
              tuple(vals) in boxes, "duplicate_or_invalid_branch")
        boxes.remove(tuple(vals))
        a,z=lo.copy(),hi.copy()
        for j,v in zip(cols, vals):
            a[j]=z[j]=v
        mode=leaf["kind"]
        guard(mode in ("bound","infeasible"), "unknown_branch")
        b=dual_bound(model,c if mode=="bound" else [0]*len(c),a,z,leaf["multipliers"])
        if mode=="infeasible":
            guard(b>0, "branch_infeasibility_unproved")
        else:
            finite.append(b)
    guard(not boxes,"missing_branch")
    return min(finite) if finite else None


def result_from_job(envelope, job_id):
    guard(type(envelope) is dict and envelope.get("job_id")==job_id and
          envelope.get("state")=="succeeded", "job_not_verified_terminal")
    run=envelope.get("result")
    guard(type(run) is dict and type(run.get("exit_code")) is int and run["exit_code"]==0 and
          run.get("runtime")=="site_worker" and run.get("language")=="site-wasi-python" and
          run.get("termination") is None and run.get("stderr")=="", "invalid_runner_result")
    raw=run.get("stdout")
    guard(type(raw) is str and 0<len(raw.encode("utf-8"))<=3501, "stdout_budget")
    return json.loads(raw, parse_float=Decimal, object_pairs_hook=unique, parse_constant=bad_constant)


def verify(raw, model, result, proof=None, *, wanted=TARGET_SCIPY):
    digest=hashlib.sha256(raw).hexdigest()
    guard(shape(result,"schema problem_sha256 backend native scipy shape nnz status x objective"),
          "result_schema")
    guard(result["schema"]=="lx.highs.result.v1" and result["problem_sha256"]==digest and
          result["native"]==NATIVE and result["scipy"]==wanted and result["backend"]=="scipy.optimize.milp",
          "result_identity")
    n,m=len(model["objective"]),len(model["rows"])
    guard(result["shape"]==[m,n] and result["nnz"]==len(model["entries"]), "result_matrix_shape")
    code=result["status"]
    guard(type(code) is int and code in (0, 1, 2, 3, 4), "result_terminal_status")
    out={"problem_sha256":digest,"reported_status":code,"feasibility_checked":False,
         "optimality_checked":False,"infeasibility_checked":False}
    if proof is not None:
        lower=check_proof(model,proof,digest)
    if code != 0:
        guard(result["x"] is None and result["objective"] is None, "unexpected_nonoptimal_payload")
        guard(code != 3, "unbounded_report_for_finite_variable_bounds")
        if proof is not None and lower is None:
            guard(code==2, "conflicting_infeasibility_proof")
            out["infeasibility_checked"]=True
        return out
    guard(type(result["x"]) is list and len(result["x"])==n, "wrong_primal_length")
    x=list(map(exact_number,result["x"]))
    rounded=[Q(round(v)) if kind else v for kind,v in zip(model["integrality"],x)]
    guard(all(abs(a-b)<=EPS for a,b in zip(x,rounded)), "nonintegral_primal")
    for v in (x,rounded):
        guard(all(lo-EPS <= t <= hi+EPS for t,lo,hi in zip(v,model["lower"],model["upper"])),
              "variable_bound_violation")
        row=[Q(0) for _ in range(m)]
        for i,j,a in model["entries"]:
            row[i]+=a*v[j]
        guard(all((lo is None or lo-EPS <= t) and (hi is None or t <= hi+EPS)
                  for t,(lo,hi) in zip(row,model["rows"])), "constraint_violation")
        val=sum(c*y for c,y in zip(model["objective"],v))
        guard(abs(val-exact_number(result["objective"]))<=EPS, "incorrect_objective")
    out.update(feasibility_checked=True,objective=str(val))
    if proof is not None:
        guard(lower is not None and val>=lower-EPS, "primal_conflicts_with_certificate")
        out["certified_lower_bound"]=str(lower)
        out["optimality_checked"]=val<=lower+EPS
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("problem",type=Path)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--stdout",type=Path)
    g.add_argument("--lx-result",type=Path)
    p.add_argument("--job-id")
    p.add_argument("--certificate",type=Path)
    a=p.parse_args()
    with a.problem.open("rb") as f:
        raw=f.read(32769)
    model=load_model(raw)
    if a.lx_result:
        guard(bool(a.job_id), "job_id_required")
        result=result_from_job(parse(a.lx_result,65536),a.job_id)
    else:
        guard(a.job_id is None, "job_id_requires_envelope")
        result=parse(a.stdout,3501)
    proof=parse(a.certificate,MAX_PROOF_BYTES) if a.certificate else None
    print(json.dumps(verify(raw,model,result,proof),sort_keys=True))


if __name__=="__main__":
    main()
