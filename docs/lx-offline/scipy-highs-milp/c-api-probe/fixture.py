#!/usr/bin/env python3
"""Render exact freight fixtures or verify actual C API output; never run a solver."""
import argparse
from fractions import Fraction as Q
import hashlib
import importlib.util
import json
from pathlib import Path

job = Path(__file__).resolve().parent.parent / "lx-job"
spec = importlib.util.spec_from_file_location("lx_independent_highs", job / "verify_result.py")
cert = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cert)

CASES = (
    ("lp", "bf813cecb6ff986bbde09c1dca383d654c22f13178fb79ba8bf34691519cf706", Q(18457, 21)),
    ("milp", "d43e958d413371ae0db8fd07f352dc1f41481d8209f273049a7b08cd03fc8f67", Q(898)),
)

def fixed():
    for name, digest, expected in CASES:
        raw = (job / f"freight-{name}.json").read_bytes()
        cert.guard(hashlib.sha256(raw).hexdigest() == digest, "fixed_freight_digest")
        model = cert.load_model(raw)
        proof = cert.parse(job / f"freight-{name}.certificate.json", cert.MAX_PROOF_BYTES)
        cert.guard(cert.check_proof(model, proof, digest) == expected, "unexpected_exact_bound")
        yield name, digest, model, expected

def c_values(seq):
    return "{" + ",".join(str(x) for x in seq) + "}"

def render():
    out = [
        "/* Generated solely from the exact checked-in freight data. */",
        "struct model { const char *hash; HighsInt n,m,nz,milp;",
        "const double *cost,*xl,*xu,*rl,*ru,*value;",
        "const HighsInt *has_lower,*has_upper,*start,*index,*integrality; };",
    ]
    for name,digest,model,_ in fixed():
        n,m=len(model["objective"]),len(model["rows"])
        nz=len(model["entries"])
        cert.guard((m,n,nz)==(31,60,120) and sum(model["integrality"])==(60 if name=="milp" else 0), "fixture_shape")
        bycol = [[] for _ in range(n)]
        for row,col,val in model["entries"]:
            bycol[col].append((row,val))
        pos=[0]; indices=[]; values=[]
        for col in bycol:
            for row,value in sorted(col):
                indices.append(row)
                values.append(value)
            pos.append(len(indices))
        for kind, field, seq in [
            ("double","cost",model["objective"]),("double","xl",model["lower"]),
            ("double","xu",model["upper"]),("double","rl",[x[0] or 0 for x in model["rows"]]),
            ("double","ru",[x[1] or 0 for x in model["rows"]]),("double","value",values),
            ("HighsInt","has_lower",[int(x[0] is not None) for x in model["rows"]]),
            ("HighsInt","has_upper",[int(x[1] is not None) for x in model["rows"]]),
            ("HighsInt","start",pos),("HighsInt","index",indices),
            ("HighsInt","integrality",model["integrality"]),
        ]:
            out.append(f"static const {kind} {name}_{field}[] = {c_values(seq)};")
        fields = ",".join(f"{name}_{f}" for f in
            ("cost","xl","xu","rl","ru","value","has_lower","has_upper","start","index","integrality"))
        out.append(f'static const struct model {name} = {{"{digest}",{n},{m},{nz},{int(name=="milp")},{fields}}};')
    return "\n".join(out)

def check(stdout):
    with stdout.open("rb") as f:
        raw=f.read(4001)
    cert.guard(len(raw)<=4000 and raw.endswith(b"\n") and b"\r" not in raw, "stdout_size_or_encoding")
    lines=raw.splitlines()
    cert.guard(len(lines)==2, "exact_two_cases")
    verified={}
    for line,(name,digest,model,lower) in zip(lines,fixed()):
        r=json.loads(line,parse_float=cert.Decimal,parse_constant=cert.bad_constant,object_pairs_hook=cert.unique)
        cert.guard(cert.shape(r,"schema backend highs problem_sha256 shape nnz model_status objective x")
            and (r["schema"],r["backend"],r["highs"],r["problem_sha256"])==
                ("lx.highs.c-api.fixture.v1","highs.c_api","1.12.0",digest)
            and r["shape"]==[31,60] and type(r["nnz"]) is int and r["nnz"]==120
            and type(r["model_status"]) is int and r["model_status"]==7, "output_identity_or_status")
        cert.guard(type(r["x"]) is list and len(r["x"])==60, "primal_shape")
        x=list(map(cert.exact_number,r["x"]))
        rounded=[Q(round(v)) if k else v for v,k in zip(x,model["integrality"])]
        cert.guard(all(abs(a-b)<=cert.EPS for a,b in zip(x,rounded)), "integrality")
        for v in (x,rounded):
            cert.guard(all(lo-cert.EPS<=z<=hi+cert.EPS for z,lo,hi in
                zip(v,model["lower"],model["upper"])), "variable_bound")
            sums=[Q(0)]*31
            for i,j,a in model["entries"]:
                sums[i]+=a*v[j]
            cert.guard(all((lo is None or lo-cert.EPS<=z) and (hi is None or z<=hi+cert.EPS)
                for z,(lo,hi) in zip(sums,model["rows"])), "row_bound")
            obj=sum(c*z for c,z in zip(model["objective"],v))
            cert.guard(abs(obj-cert.exact_number(r["objective"]))<=cert.EPS
                and abs(obj-lower)<=cert.EPS, "objective_or_certificate")
        verified[name]={"problem_sha256":digest,"certified_optimum":str(lower)}
    return verified

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--verify",type=Path,help="read and certify two stdout records instead of emitting C header")
    a=p.parse_args()
    print(json.dumps(check(a.verify),sort_keys=True) if a.verify else render())
