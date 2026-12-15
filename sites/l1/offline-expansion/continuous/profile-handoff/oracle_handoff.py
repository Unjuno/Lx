"""Read the actual recorded producer stdout and generate an exact rational oracle."""
import argparse
import ast
from fractions import Fraction
import hashlib
import json
from pathlib import Path

PRODUCER_REC = "6f13ba776051fd39e18fb4e6f719a08b616ba5b8675e402aeb4c00aa044c13e8"
PRODUCER_SRC = "de47546d92ef31467eed6dedc746165cefb7ccb6f5014531b5e5422ddcbb267f"
DATA = "de613806cde54654267cdb15b405cb43646ffa6a63abb5d83b021740742b5749"
PRODUCER_WASM = "d78784c3d9e733141adbd942b012e9ec2073c3191089df4ffe20947b271a8a4a"
PRODUCER_ZIP = "5b5769f8f255cb6ee2cf6ac0c07be4dea0220958cbf6ced6bb93acab5dc3e295"

def sha(b):
    return hashlib.sha256(b).hexdigest()

def check(condition, reason):
    if not condition:
        raise ValueError(reason)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("producer", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    credit = (args.producer/"guest-terminal.json").read_bytes()
    check(sha(credit)==PRODUCER_REC,"producer receipt mismatch")
    receipt = json.loads(credit)
    check(receipt["verified"] and receipt["stop_observed"] and receipt["guest_calls"]==1
          and receipt["candidate_sha256"]==PRODUCER_WASM and receipt["zip_sha256"]==PRODUCER_ZIP
          and receipt["source_sha256"]==PRODUCER_SRC and receipt["stdout_sha256"]==DATA,
          "producer did not pass")
    payload = receipt["stdout"].encode("utf8")
    check(len(payload)==225 and sha(payload)==DATA,"producer payload changed")
    source=(args.producer/"fixture_axis1.py").read_bytes()
    check(sha(source)==PRODUCER_SRC,"producer source mismatch")
    tree=ast.parse(source)
    qs=[stmt.value for stmt in tree.body if isinstance(stmt,ast.Assign)
        and any(isinstance(t,ast.Name) and t.id=="query" for t in stmt.targets)]
    check(len(qs)==1,"coordinate provenance ambiguous")
    q=ast.literal_eval(qs[0])
    check(q==[-8.0,-6.0,-4.0,-2.0,0.0,3.0,4.0,8.0,12.0],"coordinate provenance changed")
    d=json.loads(payload)
    check(d["shape"]==[2,9] and d["dtype"]=="float64"
          and len(d["values"])==2 and all(len(z)==len(q) for z in d["values"]),"shape/dtype")
    qf=list(map(Fraction,q))
    areas=[]
    for row in d["values"]:
        rf=list(map(Fraction,row))
        areas.append([(c-a)*(u+v)/2 for a,c,u,v in zip(qf,qf[1:],rf,rf[1:])])
    check(list(map(sum,areas))==[Fraction(44),Fraction(-72)],"independent integral mismatch")
    expected={"input_sha256":DATA,"input_bytes":len(payload),"input_shape":[2,9],
              "input_dtype":"float64","query":q,"operator_format":"csr","operator_shape":[8,9],
              "operator_nnz":16,"interval_areas":[list(map(float,a)) for a in areas],
              "total_areas":[float(sum(a)) for a in areas],"scipy":"1.18.1","numpy":"2.5.4"}
    end=args.output.resolve()
    with (end/"handoff.bin").open("xb") as f:
        f.write(payload)
    with (end/"expected-consumer.json").open("x") as f:
        json.dump(expected,f,sort_keys=True,separators=(",",":")); f.write("\n")

if __name__ == "__main__":
    main()

