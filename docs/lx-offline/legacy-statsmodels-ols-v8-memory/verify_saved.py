"""Verify captured local V8 diagnostic output without creating a guest."""
import json,math,re
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
p=Path(__file__).resolve().parent
def h(x):return sha256(x).hexdigest()
def need(b,s):
    if not b:raise ValueError(s)
raw=(p/"evidence.json").read_bytes()
need(h(raw)=="51d29690cff246889d6a5d44eb78aad7b906805cee1d5b773b7aa438ab3ef577","evidence digest")
e=json.loads(raw)
need(h((p/"probe-as-executed.js.txt").read_bytes())==e["recorded_script_sha256"],"adapter digest")
lo=e["results"]["96_MiB"];hi=e["results"]["192_MiB"]
need(all(lo[k]==hi[k]==v for k,v in e["matched_pins"].items()),"unequal runtime/project pins")
need(e["commands"]["only_changed_experiment_variable"]=="node --wasm-max-mem-pages=3072 vs =1536","unequal experimental conditions")
for r in (lo,hi):
    need(r["hosted_jobs"]==0 and r["guests"]==1 and r["denied_host_calls"]==0 and
         r["custom_lx_meter"] is False and not r["stdout_truncated"] and not r["stderr_truncated"],"bad constraint/scope")
need(lo["exit"]==1 and lo["trap"] is None and not lo["stdout"] and lo["linear_bytes_at_return"]==96*2**20-65536,
     "incorrect memory failure classification")
err=re.sub(r"\x1b\[[0-9;]*m","",lo["stderr"])
need("Unable to allocate output buffer" in err and "scipy/stats" in err and
     "MemoryError" in err and "lx-stage:original-regression-OLS" not in err,"failure location changed")
need(hi["exit"]==0 and hi["trap"] is None and hi["linear_bytes_at_return"]==122159104 and
     h(hi["stdout"].encode())==e["cold_canonical_stdout_sha256"],"successful terminal mismatch")
t=json.loads(hi["stdout"])
need(t["platform"]=="wasi" and t["libraries"]["statsmodels"]=="0.14.5" and t["exact_statsmodels_sources"]==44,"wrong library provenance")
expected=[("legacy_six_points",(1,2,1,0)),("independent_changed_input",(4,-1,Q(35,47),6))]
errors=[]
for seen,(name,values) in zip(t["output"],expected,strict=True):
    need(seen["label"]==name and len(seen["params"])==2,"wrong output case")
    for x,v in zip(seen["params"]+[seen["r_squared"],seen["rss"]],values,strict=True):
        need(type(x) in (float,int) and math.isfinite(x) and abs(x-float(v))<1e-12,"independent numerical mismatch")
        errors.append(abs(x-float(v)))
need(all(e["snapshot_methods"][p]["image_bytes"]>96*2**20 for p in ("published_full_only","exact_narrow_only")),"unexpected images")
print(json.dumps({"numerical_checks":len(errors),"max_abs_error":max(errors),"matched_identities":len(e["matched_pins"]),
    "memory_failure_observed":True,"rerun_guests":0,"site_calls":0,"scope":"local stock donor v8; not LX runtime/meter"},sort_keys=True))
