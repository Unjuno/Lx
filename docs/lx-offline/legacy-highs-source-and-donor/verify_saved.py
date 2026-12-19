"""Saved-only HiGHS verification."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
d=Path(__file__).resolve().parent
check=runpy.run_path(str(d/"verify_stdout.py"))["verify"]
p=(d/"workload.py").read_bytes()
n=json.loads((d/"corrected-native-evidence.json").read_bytes())
w=json.loads((d/"corrected-public-wasi-evidence.json").read_bytes())
w0=json.loads((d/"excluded-altered-model.json").read_bytes())
def need(c,m):
    if not c:raise ValueError(m)
need(sha256(p).hexdigest()==w["source_sha256"],"source digest")
need(w0["approved_as_original_first"] is False and w0["old_transcription"]=={"upper":"+inf","cost":0},"excluded model missing")
need(w["exit"]==0 and w["guest_instances"]==1 and w["production_jobs"]==0
     and not w["trap"] and not w["stderr"] and not w["truncated"],"invalid terminal")
for row,version,interface in ((n,"1.10.0","independent-highspy-package"),(w,"1.12.0","SciPy-vendored-native-core")):
    raw=row["output"].encode()
    need(sha256(raw).hexdigest()==row["stdout_sha256"],"output digest")
    c=check(raw)
    need(c==row["certificate"] and c["highs_version"]==version and c["interface"]==interface,"wrong certificate or implementation")
print(json.dumps({"old_exact_native":n["certificate"],"donor_alternative":w["certificate"],
                  "guests_started":0,"official_l1":"not verified"},sort_keys=True))
