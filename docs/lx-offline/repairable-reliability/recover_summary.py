"""Verify the saved job first, then materialize byte-identical typed reliability NPYs."""
import base64,json,re,runpy,sys
from hashlib import sha256
from pathlib import Path

root=Path(__file__).resolve().parent
scope=runpy.run_path(str(root/"project_tool.py"))["scope"]
if len(sys.argv)!=5:raise SystemExit("usage: recover_summary.py PREPARED ACCEPTED RESULT NEW_DIR")
p,a,r,target=map(Path,sys.argv[1:])
read=scope["read"]
a=json.loads(read(a,32768));r=json.loads(read(r,32768))
cert=scope["certify"](read(p/"project.zip",256*1024),json.loads(read(p/"manifest.json",16384)),a,r)
out=json.loads(r["result"]["stdout"])
staged={}
for c in out["cases"]:
    if c["status"]!="solved":continue
    i=c["id"]
    if not re.fullmatch(r"[a-z0-9-]{1,32}",i) or i in staged:raise ValueError("invalid or duplicate output name")
    raw=base64.b64decode(c["output_npy_base64"],validate=True)
    if sha256(raw).hexdigest()!=c["output_npy_sha256"]:raise ValueError("field hash mismatch")
    staged[i]=raw
target.mkdir(mode=0o700)
for i,raw in staged.items():
    with (target/(i+"-summary.npy")).open("xb") as f:f.write(raw)
print(json.dumps(dict(job_id=cert["job_id"],fields={i:sha256(raw).hexdigest() for i,raw in staged.items() },
                      certificate=cert["certificate"]),sort_keys=True))
