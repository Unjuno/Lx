"""Independent, stdlib-only oracle for original and changed experiment-grid results."""
import hashlib
import json
import sys

def no_duplicate(pairs):
    result=dict(pairs)
    if len(result)!=len(pairs):
        raise ValueError("duplicated result key")
    return result

raw=sys.stdin.buffer.read(4000)
if not 0<len(raw)<4000 or not raw.endswith(b"\n"):
    raise SystemExit("missing, large or truncated output")
a=json.loads(raw,object_pairs_hook=no_duplicate)
fixed=("5dd96885163479b724e988a583b98bbc868cb97a4ce9d08e7420d08284688f24",
       "bf7248c5350922e8c895eff8901cb24d47c22f92b3b8ec71f91afb86e6bea3ca")
expected=[
    {"package":"numpy","accepted":["2.2.6","2.5.4"],"grid":[
        {"alpha":-1,"beta":3},{"alpha":-1,"beta":7},{"alpha":2,"beta":3},{"alpha":2,"beta":7}]},
    {"package":"scipy","accepted":["1.15.3","1.18.1"],"grid":[
        {"alpha":1,"beta":0},{"alpha":1,"beta":1},{"alpha":4,"beta":0},{"alpha":4,"beta":1},
        {"alpha":5,"beta":0},{"alpha":5,"beta":1}]}]
assert type(a) is dict and set(a)=={"schema","python","versions","inputs_sha256","cases","noninteger_input_rejected"}
assert a["schema"]=="lx.experiment-grid-proof/v1" and a["python"]=="3.15.2"
assert a["versions"]=={"attrs":"26.1.0","cycler":"0.12.1","packaging":"26.4"}
assert a["inputs_sha256"]==list(fixed)
assert a["noninteger_input_rejected"] is True and a["cases"]==expected
assert all(type(row[k]) is int for case in a["cases"] for row in case["grid"] for k in ("alpha","beta"))
print(json.dumps({"libraries":3,"fixed_and_changed_cases":2,"matched_versions":4,
                  "experiment_rows":10,"numeric_values":20,"malformed_input_rejected":True,
                  "stdout_sha256":hashlib.sha256(raw).hexdigest()},sort_keys=True))
