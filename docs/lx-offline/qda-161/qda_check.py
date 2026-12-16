"""Validate shape, labels and numeric agreement with rational QDA algebra."""
import json
import math
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from qda_oracle import reference


def distinct(pairs):
    row=dict(pairs)
    if len(row)!=len(pairs):
        raise ValueError("duplicate response keys")
    return row


def verify(data,raw):
    if not 0<len(raw)<4000:
        raise ValueError("invalid response size")
    got=json.loads(raw,object_pairs_hook=distinct)
    want=reference(data)
    if type(got) is not dict or got.keys()!=want.keys():
        raise ValueError("wrong model fields")
    def compare(a,b):
        if type(b) is list:
            if type(a) is not list or len(a)!=len(b):
                raise ValueError("wrong response shape")
            return max(compare(x,y) for x,y in zip(a,b))
        if type(b) is int:
            if type(a) is not int or a!=b:
                raise ValueError("unmatched class label")
            return 0.
        if type(a) not in (float,int) or not math.isfinite(a):
            raise ValueError("non-finite or non-numeric response")
        return abs(a-b)
    out={}
    for key,m in got.items():
        if type(m) is not dict or m.keys()!=want[key].keys():
            raise ValueError("wrong output field")
        errors={k:compare(v,want[key][k]) for k,v in m.items()}
        if max(errors.values())>2e-11:
            raise ValueError("posterior or covariance mismatch")
        if any(abs(sum(row)-1.)>2e-13 for row in m["prob"]):
            raise ValueError("probabilities not normalized")
        if any(abs(math.exp(x)-v)>2e-13 for logits,y in zip(m["log_prob"],m["prob"])
               for x,v in zip(logits,y)):
            raise ValueError("probability/log-probability mismatch")
        out[key]={"queries":len(m["predicted"]),"predicted":m["predicted"],"errors":errors}
    return out


if __name__=="__main__":
    print(json.dumps(verify((HERE/"qda-job.json").read_bytes(),sys.stdin.buffer.read()),
                     separators=(",",":"),allow_nan=False))
