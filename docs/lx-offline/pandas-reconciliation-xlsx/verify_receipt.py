"""Read the exact already-completed guest result without starting a new process or guest."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
# A specific repository directory under our control, not arbitrary CWD/PYTHONPATH.
sys.path.insert(0,str(ROOT))
from oracle import audit,dictionary,recover

def main():
    start=ROOT/"receipts/started.json"
    end=ROOT/"receipts/terminal.json"
    started=start.read_bytes()
    terminal=end.read_bytes()
    record=json.loads(terminal)
    if record["started_sha256"]!=sha256(started).hexdigest() or record["exit_code"]!=0 or (
        record["termination"] is not None or record["instances"]!=1 or record["stderr"]
    ):
        raise ValueError("completed one-guest terminal required")
    if "No module named 'join_oracle'" not in record["oracle"] or record["verified"] is not False:
        raise ValueError("unexpected original verification status")
    for name in ("oracle.py","join_oracle.py","left.csv","right.csv","dictionary.txt"):
        if sha256((ROOT/name).read_bytes()).hexdigest()!=record["sha256"][name]:
            raise ValueError("original pinned verifier/input drift: "+name)
    source=(record["stdout"]).encode()
    envelope=json.loads(source)
    z=dictionary(ROOT/"dictionary.txt")
    result=audit(envelope,(ROOT/"left.csv").read_bytes(),(ROOT/"right.csv").read_bytes(),z)
    workbook=recover(envelope,z)
    if len(sys.argv)==2:
        with Path(sys.argv[1]).open("xb") as f:
            f.write(workbook)
    print(json.dumps(dict(terminal_sha256=sha256(terminal).hexdigest(),
          started_sha256=sha256(started).hexdigest(),stdout_sha256=sha256(source).hexdigest(),
          xlsx_bytes=len(workbook),stdout_bytes=len(source),verified_after_readback=True,**result),
          sort_keys=True,indent=2))

if __name__=="__main__":
    main()
