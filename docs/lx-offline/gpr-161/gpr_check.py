"""Check every fitted prediction, covariance, uncertainty and likelihood."""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from gpr_oracle import expected


def distinct(items):
    out=dict(items)
    if len(out)!=len(items):
        raise ValueError("duplicate response fields")
    return out


def verify(raw):
    if not 0<len(raw)<4000:
        raise ValueError("invalid output size")
    got=json.loads(raw,object_pairs_hook=distinct)
    want=expected()
    if type(got) is not dict or set(got)!={"mean","cov","std","lml"}:
        raise ValueError("wrong GP result fields")
    def error(x,y):
        if type(y) is list:
            if type(x) is not list or len(x)!=len(y):
                raise ValueError("wrong GP result dimensions")
            return max(error(a,b) for a,b in zip(x,y))
        if type(x) not in (float,int) or not math.isfinite(x):
            raise ValueError("nonfinite GP result")
        return abs(x-y)
    errors={k:error(got[k],want[k]) for k in got}
    if max(errors.values())>2e-12:
        raise ValueError("posterior or likelihood oracle mismatch")
    return dict(queries=5,covariance_entries=25,det=want["det"],errors=errors,lml=got["lml"])


if __name__=="__main__":
    print(json.dumps(verify(sys.stdin.buffer.read()),separators=(",",":"),allow_nan=False))
