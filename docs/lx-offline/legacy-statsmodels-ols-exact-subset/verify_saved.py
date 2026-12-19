"""Read the genuine saved donor result, never call a runner."""
from fractions import Fraction as Q
from hashlib import sha256
import json,math
from pathlib import Path
root=Path(__file__).resolve().parent
def h(b):return sha256(b).hexdigest()
def demand(p,msg):
    if not p:raise ValueError(msg)
proof=(root/'evidence.json').read_bytes()
demand(h(proof)=="edeba4ac3af36fd4393ed0d83cd7c9994860e145b86558db1b00347d4be66fb3","evidence changed")
j=json.loads(proof); e=j["run"]; a=j["v71_local_parse"]
f=(root/"fixture.json").read_bytes()
demand(h(f)==e["fixture_sha256"] and h((root/"workload.py").read_bytes())==e["code_sha256"] and
       h((root/"overlay-manifest.json").read_bytes())==e["overlay_manifest_sha256"],"input pins")
demand(e["exit_code"]==0 and e["trap"] is None and not e["truncated"] and e["run_returned"] is True
       and e["guest_count"]==1 and e["hosted_jobs"]==0 and e["old_top_level_api_used"] is False,"terminal/scope")
demand(e["fuel_used"]==13615502052 and e["limits"]["fuel"]==24000000000,"fixed diagnostic limits")
demand(a["guest_starts"]==a["site_calls"]==0 and a["directory_files"]==a["verified_content_hashes"]==70 and
       a["malformed_input_refusals"]==2 and a["positive"] is True,"local parser scope")
demand(len(j["assembly"]["package_file_sha256"])==70 and j["assembly"]["directory_dependency_id"]==a["directory_id"]
       and j["assembly"]["project_id"]==a["project_id"],"assembly/pin mismatch")
def finite(x):
    raise ValueError("nonfinite: "+x)
obs=json.loads(e["stdout"],parse_constant=finite)
demand(obs==e["observed"] and obs["platform"]=="wasi" and obs["libraries"]["statsmodels"]=="0.14.5" and
       obs["exact_statsmodels_sources"]==44 and not obs["native_lowess"]["loaded"],"runtime/source mismatch")
u=json.loads(f)
demand(len(obs["output"])==len(u["rows"])==2,"case count")
x=list(map(Q,u["x"])); sx=sum(x); xx=sum(v*v for v in x); n=len(x)
count=0; err=0
for r,o in zip(u["rows"],obs["output"],strict=True):
    demand(o["label"]==r["label"] and len(o["params"])==2,"row identity")
    y=list(map(Q,r["y"]))
    b=(n*sum(a*b for a,b in zip(x,y))-sx*sum(y))/(n*xx-sx*sx)
    a0=(sum(y)-b*sx)/n
    ss=sum((v-a0-b*t)**2 for v,t in zip(y,x)); total=sum(v*v for v in y)-sum(y)**2/n
    for real,ref in zip(o["params"]+[o["r_squared"],o["rss"]],(a0,b,1-ss/total,ss),strict=True):
        demand(type(real) in (int,float) and math.isfinite(real) and abs(real-float(ref))<1e-12,"independent OLS mismatch")
        count+=1;err=max(err,abs(real-float(ref)))
print(json.dumps({"verified_numeric":count,"max_abs_error":err,"v71_directory_hashes":70,"guest_starts":0,"site_calls":0,
  "scope":"standalone exact-source subset, not old top-level API or L1"},sort_keys=True))
