"""Verify each batch result using two prior independent native oracles and standalones."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

ROOT=Path(__file__).resolve().parent
PINS={
    "oracle_alignment.py":"9bfeb1d5daac6478ab6445f47a47d9ef04af3aa345f793a176648f77862395f6",
    "oracle_weighted.py":"a2f56be9cedef3be13b593f2598082b9dbf4811d199bcb89f0a91b432bdfe4fc",
    "standalone_alignment.json":"b3e0e2384a30b2caf8e43cc1b2a2b798e69a02b6c2697583a960f07b11c323ce",
    "standalone_weighted.json":"d4fc9c7627c73f75861c10a242d90e5881f344946e77f1ee01bcccc154528ff4",
}

def require(ok,error):
    if not ok:
        raise ValueError(error)


def exact(name):
    b=(ROOT/name).read_bytes()
    require(sha256(b).hexdigest()==PINS[name],"independent benchmark source pin")
    return b


def audit(got):
    require(set(got)=={"schema","alignment","weighted"} and type(got["schema"]) is int
            and got["schema"]==1,"strict combined result")
    for name in PINS:
        exact(name)
    audit_a=runpy.run_path(str(ROOT/"oracle_alignment.py"))["audit"]
    audit_w=runpy.run_path(str(ROOT/"oracle_weighted.py"))["audit"]
    raw={n:(ROOT/n).read_bytes() for n in ("left.nc","right.nc","areq.json","weighted.nc","wreq.json")}
    result={"alignment":audit_a(got["alignment"],raw["left.nc"],raw["right.nc"],raw["areq.json"]),
            "weighted":audit_w(got["weighted"],raw["weighted.nc"],raw["wreq.json"])}
    for side in ("alignment","weighted"):
        original=json.loads(exact("standalone_"+side+".json"))
        current=json.dumps(got[side],sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
        require(original["stdout"]==current,"standalone typed byte parity "+side)
        result[side]["byte_parity"]=True
        result[side]["stdout_sha256"]=sha256(current.encode()).hexdigest()
    return result


if __name__=="__main__":
    print(json.dumps(audit(json.load(sys.stdin)),sort_keys=True))
