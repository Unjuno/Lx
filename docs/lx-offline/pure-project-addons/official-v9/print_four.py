"""Publish only the known synthetic normal-termination values for the fixed four v9 cases."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
LOCK_SHA="5fb0e61dce16e1520b5226494bec1ad5b253ec9e3c3963d789e84e9a8f0d620f"

def get(path,limit):
    with path.open('rb') as f:
        b=f.read(limit+1)
    if len(b)>limit:
        raise ValueError("fixed evidence size exceeded")
    return json.loads(b)

def main():
    assert len(sys.argv)==3
    proof,name=Path(sys.argv[1]),sys.argv[2]
    payload=(HERE/"wheel-lock.json").read_bytes()
    assert len(payload)<65536 and sha256(payload).hexdigest()==LOCK_SHA
    lock=json.loads(payload)
    cfg=lock["profiles"][name]
    terminal=get(proof/"terminal.json",8192)
    a=get(proof/"archive.json",8192)
    x,y=[get(proof/f"read-{i}.json",8192) for i in (1,2)]
    assert terminal["case"]==name and terminal["guest_starts"]==1 and terminal["archive_reads"]==2
    assert terminal["source_runtime"]=="public-exact-v43-ode" and terminal["state"]=="verified"
    assert terminal["read_pids"]==[x["pid"],y["pid"]] and x["pid"]!=y["pid"]
    assert terminal["material"]["wheel_sha256"]==lock["sources"][cfg["wheel"]]["sha256"]
    assert terminal["material"]["provenance"]=="official-fixed-wheel-body-RECORD-and-exact-Project"
    for k in ("job_id","attempt_id","runtime_build","execution_stop_observed","state","result"):
        assert a[k]==x["receipt"][k]==y["receipt"][k]
    r=a["result"]
    assert a["state"]=="succeeded" and a["execution_stop_observed"] is True and r["termination"] is None and r["exit_code"]==0
    assert r["project_sha256"]==cfg["project"][1]
    raw=r["stdout"].encode("utf-8")
    assert len(raw)<4000 and raw.endswith(b"\n") and raw.count(b"\n")==1
    assert [len(raw),sha256(raw).hexdigest()]==cfg["numeric_oracle_input"]
    print(json.dumps({"schema":"lx.v9.official-synthetic-result/v1","case":name,
                      "project_sha256":r["project_sha256"],"raw_bytes":len(raw),
                      "raw_sha256":sha256(raw).hexdigest(),"raw_stdout":r["stdout"],
                      "guest_invocations":1,"readback_processes":2},sort_keys=True,separators=(",",":"),allow_nan=False))

if __name__=="__main__":
    main()
