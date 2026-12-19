"""Recheck previously captured scientific output, with no guest or network."""
import copy,hashlib,json
from pathlib import Path
from runpy import run_path
root=Path(__file__).resolve().parent
helpers=run_path(str(root/'verify.py'))
decode,verify=helpers['decode'],helpers['verify']
def data(f):
    p=root/f
    if p.stat().st_size>40000:raise ValueError("unexpected file size")
    return p.read_bytes()
def digest(x):return hashlib.sha256(x).hexdigest()
def need(b,msg):
    if not b:raise ValueError(msg)
raw=data("local-evidence.json")
need(digest(raw)=="31e54208a04b858680863f026c1ae935f52b8bababb75e292f539bfe92e7bb87","captured evidence changed")
e=decode(raw)
need(e["schema"]=="lx.statsmodels-ols-local-evidence/v1","invalid evidence schema")
fixture=data("fixture.json")
f=decode(fixture)
casefiles={"HOSTA":"workload.py","WASIA":"workload.py","WASIB":"workload.py",
  "WASIC":"workload-instrumented.py","WASID":"workload-narrow.py","WASIE":"workload-instrumented.py"}
need(set(e["attempts"])==set(casefiles),"attempt roster changed")
for name,x in e["attempts"].items():
    need(x["attempt"]==name and x["run_returned"] is True,"unmatched/unclosed attempt")
    need(x["fixture_sha256"]==digest(fixture),"fixture changed")
    need(x["code_sha256"]==digest(data(casefiles[name])),"workload changed")
    need("hosted_jobs" not in x or x["hosted_jobs"]==0,"not local scope")
for name,b in {"WASIA":650_000_000,"WASIB":1_600_000_000,"WASIC":6_400_000_000,"WASID":6_400_000_000}.items():
    x=e["attempts"][name]
    need(x["exit_code"] is None and x["trap"]=="out of fuel" and x["fuel_used"]==b and not x["stdout"],"false failure classification")
w=e["attempts"]["WASIE"]
h=e["attempts"]["HOSTA"]
def accept(x,platform,version):
    need(x["state"]=="succeeded" and x["exit_code"]==0 and not x["trap"] and not x["truncated"],"non-successful terminal")
    o=decode(x["stdout"])
    need(x["observed"]==o,"printed evidence and decoded output differ")
    return verify(o,f,platform,version)
need(w["profile_is_lx"] is False and w["old_top_level_api_used"] is True and w["guest_count"]==1,"claim exceeds scope")
need(w["fuel_used"]==17_124_514_274 and w["fuel_used"]<w["limits"]["fuel"],"unexpected budget evidence")
need(w["stderr"].splitlines()==w["stage_marks"]==["lx-stage:"+n for n in ("boot","numpy","pandas","deps","api","original")],"unexpected diagnostic stderr")
need(not h["stderr"] and h["expected_guest_count"]==0,"unexpected host evidence")
answers={"host":accept(h,"linux","0.14.5"),"donor":accept(w,"wasi","0.15.0")}
tests=[("platform_or_version",lambda d:d["observed"]["libraries"].update(statsmodels="0.14.5")),
       ("wrong_input_output",lambda d:d["observed"]["output"][1].update(params=[1,2])),
       ("wrong_native_module",lambda d:d["observed"]["native_lowess"].update(builtin=False)),
       ("truncation",lambda d:d.update(truncated=["stdout"])),
       ("wrong_exit",lambda d:d.update(exit_code=1))]
refused=[]
for name,mutate in tests:
    copy_of=copy.deepcopy(w)
    mutate(copy_of)
    copy_of["stdout"]=json.dumps(copy_of["observed"],allow_nan=False)
    try:accept(copy_of,"wasi","0.15.0")
    except ValueError:refused.append(name)
need(len(refused)==len(tests),"mutation unexpectedly admitted")
print(json.dumps({"host":answers["host"],"donor":answers["donor"],"retained_failures":4,"mutations_refused":len(refused),
                  "new_guests":0,"hosted_jobs":0},sort_keys=True))
