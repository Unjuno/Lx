"""Emit only the fixed public synthetic numerical result of one passed CI profile."""
import json
from hashlib import sha256
from pathlib import Path
import sys

proof=Path(sys.argv[1])
profile=sys.argv[2]
assert profile in {"experiment-grid-attrs-packaging-cycler","more-itertools-windowing-example",
                   "more-itertools-windowing-alternate","svgpathtools"}
terminal=json.loads((proof/"terminal.json").read_bytes())
reads=[json.loads((proof/("read-%s.json"%i)).read_bytes()) for i in (1,2)]
assert terminal["state"]=="verified" and terminal["case"]==profile
assert terminal["guest_starts"]==1 and terminal["archive_reads"]==2
assert reads[0]["pid"]!=reads[1]["pid"] and reads[0]["receipt"]==reads[1]["receipt"]
receipt=reads[1]["receipt"]
assert receipt["execution_stop_observed"] and receipt["state"]=="succeeded"
assert receipt["job_id"]==terminal["job_id"] and receipt["attempt_id"]==terminal["expected_attempt_id"]
assert receipt["runtime_build"]==terminal["expected_runtime_build"] and receipt["result"]["case"]==profile
result=receipt["result"];raw=result["stdout"].encode()
assert 0<len(raw)<4000 and raw.endswith(b"\n") and sha256(raw).hexdigest()==terminal["stdout_sha256"]
assert result["stdout_sha256"]==terminal["stdout_sha256"]
print("LX_PUBLIC_FIXTURE_RESULT "+json.dumps({"case":profile,"raw_stdout":result["stdout"],
    "stdout_bytes":len(raw),"stdout_sha256":terminal["stdout_sha256"]},
    sort_keys=True,separators=(",",":")))
