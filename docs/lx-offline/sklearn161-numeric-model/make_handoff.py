"""Consume an observed independent train terminal; stage only numeric prediction input."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from oracle import DATA,audit
from nb_numeric import dump

source,model,job=map(Path,sys.argv[1:])
receipt=json.loads(source.read_bytes())
result=receipt["result"]
assert receipt["kind"]=="train" and receipt["guest_count"]==1 and receipt["status"]=="COMPLETED"
assert result["exit_code"]==0 and result["termination"] is None and not result["stderr"]
assert receipt["stdout_sha256"]==sha256(result["stdout"].encode()).hexdigest()
row=json.loads(result["stdout"])
verified=audit(row,"train")
raw=dump(row["model"])
digest=sha256(raw).hexdigest()
assert verified==receipt["verification"] and digest==row["model_sha256"]
for path,data in [(model,raw),(job,(json.dumps(
    dict(kind="predict",queries=DATA["heldout"],model_sha256=digest),
    separators=(",",":"))+"\n").encode("ascii"))]:
    with path.open("xb") as output:
        output.write(data)
print(digest)
