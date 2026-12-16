"""Check retained results offline without importing a solver."""
import hashlib
import json
import sys
from pathlib import Path
from profile import select

FORMATS={"dynamics":"lx-qutip-result-v1","bipartite":"lx-qutip-bipartite-result-v1"}
GOLD={
 "open":"dab6b7585b2ac56bb5532bea255df80402570849b8d1f436f5ae9722d077bded",
 "closed":"39549c05e7e78c84d6d74418eaff76075ae1bd0e9177324b45a5dace7a0afb4c",
 "bell":"8b65e3148bab73cdbc877eb30c3e1639a818c067483156806b59b65d300df782",
 "correlated":"7dbef12a3af35c1ac5d8d2d8b3b334b5d63e8a8de1b673d0ce4dc90a161964bb"
}
def sha(b):
    return hashlib.sha256(b).hexdigest()
def need(ok,error):
    if not ok:
        raise ValueError(error)
def recover(model,result,digest):
    mode=select(model)
    need(0<len(result)<=3900 and sha(result)==digest,"result identity mismatch")
    r=json.loads(result)
    need(r["format"]==FORMATS[mode] and r["model_sha256"]==sha(model),"model/result mismatch")
    return mode
def check_suite(path):
    a=json.loads((path/"guest-attempt.json").read_bytes())
    t=json.loads((path/"guest-terminal.json").read_bytes())
    for k in ("inputs","code_sha256","wasm_sha256","zip_sha256","modes","fuel_cap","memory_max_mib"):
        need(a[k]==t[k],"receipt mismatch")
    need(a["status"]=="started" and a["stop_observed"] is False and t["status"]=="unified_guest_pass"
         and t["stop_observed"] is True and t["exit_code"]==0 and t["guest_calls"]==1
         and 0<t["fuel_used"]<=650_000_000,"no valid terminal")
    data=[]
    need(set(t["exports"])==set(t["inputs"])==set(GOLD),"unexpected result set")
    for k in GOLD:
        model=Path(__file__).with_name("model-"+k+".json").read_bytes()
        n=t["exports"][k]
        need(n["file"]=="result-"+k+".json","invalid file path")
        raw=(path/n["file"]).read_bytes()
        need(n["bytes"]==len(raw) and sha(model)==t["inputs"][k],"receipt data mismatch")
        need(recover(model,raw,n["sha256"])==t["modes"][k],"mode mismatch")
        need(sha(raw)==GOLD[k],"output differs from independent prior verified result")
        data.append(raw)
    merged=b"".join(data)
    need(sha(merged)==t["stdout_sha256"] and len(merged)==t["stdout_bytes"],"stdout identity mismatch")
    return {"status":"four_independently_verified_outputs_recovered_byte_exactly","guest_calls":0,"results":GOLD}
if __name__=="__main__":
    args=sys.argv[1:]
    if len(args)==2 and args[0]=="suite":
        print(json.dumps(check_suite(Path(args[1])),sort_keys=True))
    elif len(args)==3:
        print(recover(Path(args[0]).read_bytes(),Path(args[1]).read_bytes(),args[2]))
    else:
        raise SystemExit("usage: recover.py MODEL RESULT SHA256 | recover.py suite JOURNAL")
