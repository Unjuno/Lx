"""Offline, explicitly authorized profile selection for one portable LX job.

This compiler makes no network calls and never uploads or migrates data.
Only exact locally tested builds or explicitly revalidated local native
probes are recognized. The L1 candidate is
a local validation target, not a hosted acceptance certificate.
"""
import argparse
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from library_catalog import ROOT, BUILD as SITE_BUILD, build_catalog, normalize
from workflow_plan import (NATIVE_PROFILE, LOCAL_ORIGIN, HASH, IDENT, INPUT_NAME,
                           canonical, sha, validate, plan)
from native_engine import build_id

SITE_PROFILE="l1-candidate-v1"
PROFILES=(SITE_PROFILE,NATIVE_PROFILE)
NATIVE_BUILD="aa2316dfebd07df18f8ce7357df8ef8a8899fd2140545b04d7b65da00a0d7bef"
# Operation keys identify fixed behavior probes, not a library's whole API.
BASE={
 "numpy.ndarray": {SITE_PROFILE:("verification-outputs-extra-regression.jsonl","fp32-fp64-complex"),
               NATIVE_PROFILE:("verification-native-jobs-v2.jsonl","fit")},
 "scipy.linalg.solve":{SITE_PROFILE:("verification-outputs-regression.jsonl","linear_and_attention-1")},
 "scipy.stats.norm.cdf":{NATIVE_PROFILE:("verification-native-jobs-v2.jsonl","predict")},
 "scipy.interpolate.CubicSpline":{NATIVE_PROFILE:("verification-native-jobs-v2.jsonl","predict")},
 "statsmodels.OLS":{NATIVE_PROFILE:("verification-native-jobs-v2.jsonl","fit")},
 "sklearn.KMeans":{NATIVE_PROFILE:("verification-native-jobs-v2.jsonl","cluster")},
}
# L1's existing output descriptors are not available in the native profile.
# This adapter maps only the explicit portable output contract. Preserve
# future imports by compiling the original code independently in the guest.
SITE_PREFIX="""import os as _lx_os, json as _lx_json
_lx_fds = _lx_json.loads(_lx_os.environ["L1_OUTPUT_FDS"])
_lx_seen=set()
_lx_bad=False
def lx_emit(name, data):
    global _lx_bad
    if name not in _lx_fds or name in _lx_seen or not isinstance(data, (bytes, bytearray, memoryview)) or not 1<=len(data)<=_lx_limits[name]:
        _lx_bad=True
        raise ValueError("invalid named output")
    raw = bytes(data)
    if not 1<=len(raw)<=_lx_limits[name] or _lx_os.write(_lx_fds[name], raw) != len(raw):
        _lx_bad=True
        raise ValueError("incomplete named output")
    _lx_seen.add(name)
"""

def exact(obj,keys,label):
    if not isinstance(obj,dict) or set(obj)!=set(keys):raise ValueError("invalid "+label+" fields")

def text(x,limit):
    return isinstance(x,str) and bool(x.strip()) and "\0" not in x and len(x.encode("utf-8"))<=limit

def ident(rx,x):
    return isinstance(x,str) and rx.fullmatch(x) is not None

def uint(x,low,high):
    return type(x) is int and low<=x<=high

def load_json(path):
    def pairs(items):
        r={}
        for k,v in items:
            if k in r:raise ValueError("duplicate JSON key")
            r[k]=v
        return r
    with Path(path).open("rb") as f:raw=f.read(4*1024*1024+1)
    if len(raw)>4*1024*1024:raise ValueError("JSON exceeds 4 MiB")
    return json.loads(raw,object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))

def rows(file,build,profile):
    path=ROOT/file;records=[json.loads(x) for x in path.read_text().splitlines()]
    if records[0].get("runtime_build")!=build:raise ValueError("evidence build mismatch")
    if profile==NATIVE_PROFILE and records[0].get("execution_profile")!=NATIVE_PROFILE:
        raise ValueError("native evidence profile mismatch")
    return records

def base_evidence(operation,profile,build):
    ref=BASE.get(operation,{}).get(profile)
    if not ref:return None
    file,probe=ref
    records=rows(file,build,profile)
    found=[]
    for r in records:
        if profile==SITE_PROFILE and r.get("kind")=="case" and r.get("name")==probe:
            if r.get("pass") is True and r.get("state")=="succeeded" and r.get("stop_observed") is True and not r.get("dependency_ids"):
                found.append(r)
        elif profile==NATIVE_PROFILE and r.get("kind")=="workflow_step" and r.get("stage")==probe and r.get("state")=="completed":
            result=r.get("result",{})
            if result.get("state")=="succeeded" and result.get("stop_observed") is True and result.get("execution_manifest",{}).get("runtime_build")==build:
                found.append(result)
    if len(found)!=1:return None
    return {"file":file,"probe":probe,"scope":"specific_local_behavior"}

def library_evidence(requirement,profile,build,bundles,catalog):
    name=normalize(requirement["distribution"]);version=requirement["version"];operation=requirement["operation"]
    if profile==SITE_PROFILE:
        for r in catalog["entries"]:
            if (r["distribution"],r["version"],r["operation"],r["verdict"],r["runtime_build"])!=(name,version,operation,"pass",build):
                continue
            # Whole tested dependency vector, including its order and format,
            # must match. An arbitrary larger bundle is not the same evidence.
            expected=([{"format":"directory","dataset_id":r["bundle_ids"][0]}]+
                      [{"format":"zip","dataset_id":x} for x in r["bundle_ids"][1:]]) if r["route"]=="directory" else [{"format":"zip","dataset_id":x} for x in r["bundle_ids"]]
            if expected==bundles:
                return {"file":r["evidence_file"],"probe":r["probe"],"scope":r["role"]}
    elif profile==NATIVE_PROFILE:
        names={("pydoe3","1.0.4","factorial design"):"pyDOE3",("numdifftools","0.9.41","numerical derivative"):"numdifftools"}
        probe=names.get((name,version,operation))
        if not probe:return None
        for r in rows("verification-native-api-gaps.jsonl",build,profile):
            if r.get("kind")!="case" or r.get("name")!=probe or r.get("pass") is not True:continue
            result=r["result"];m=result["execution_manifest"]
            if result.get("state")!="succeeded" or result.get("stop_observed") is not True or m.get("runtime_build")!=build:continue
            expected=[{"format":x["format"],"dataset_id":x["dataset_id"]} for x in m.get("dependencies",[])]
            if expected==bundles:return {"file":"verification-native-api-gaps.jsonl","probe":probe,"scope":"specific_local_behavior"}
    return None

def validate_request(req):
    exact(req,{"schema","request_id","code","requirements","inputs","outputs","minimum_guest_memory_bytes","scratch_bytes","allowed_targets"},"request")
    if req["schema"]!="lx.portable_job/v1" or not ident(IDENT,req["request_id"]) or not text(req["code"],16384):
        raise ValueError("invalid request identity or code")
    if not uint(req["minimum_guest_memory_bytes"],0,512*1024*1024) or not uint(req["scratch_bytes"],0,8*1024*1024):
        raise ValueError("invalid resource requirement")
    targets=req["allowed_targets"]
    if not isinstance(targets,list) or not 1<=len(targets)<=16 or not all(ident(IDENT,x) for x in targets) or len(set(targets))!=len(targets):
        raise ValueError("invalid target allowlist")
    requirements=req["requirements"]
    if not isinstance(requirements,list) or not 1<=len(requirements)<=16:raise ValueError("explicit operation requirements required")
    for r in requirements:
        if not isinstance(r,dict):raise ValueError("invalid requirement")
        if set(r)=={"operation"}:
            if not text(r["operation"],128):raise ValueError("invalid operation")
        elif set(r)=={"distribution","version","operation"}:
            if not all(text(r[k],128) for k in r):raise ValueError("invalid library requirement")
        else:raise ValueError("invalid requirement fields")
    if len({canonical(r) for r in requirements})!=len(requirements):raise ValueError("duplicate requirement")
    for key,maxitems in (("inputs",4),("outputs",4)):
        values=req[key];names=set()
        if not isinstance(values,list) or len(values)>maxitems:raise ValueError("invalid "+key)
        for x in values:
            exact(x,{"name","sha256","bytes"} if key=="inputs" else {"name","max_bytes"},key)
            if not ident(INPUT_NAME,x["name"]) or x["name"] in names:raise ValueError("invalid name")
            names.add(x["name"])
            if key=="inputs":
                if not ident(HASH,x["sha256"]) or not uint(x["bytes"],1,262144):raise ValueError("invalid input bytes")
            elif not uint(x["max_bytes"],1,262144):raise ValueError("invalid output limit")

def validate_target(t):
    exact(t,{"id","profile","origin","runtime_build","scope","datasets","bundles"},"target")
    if not ident(IDENT,t["id"]) or t["profile"] not in PROFILES or not ident(HASH,t["runtime_build"]):raise ValueError("invalid target identity")
    if not isinstance(t["origin"],str):raise ValueError("invalid target origin")
    if t["profile"]==SITE_PROFILE:
        if t["scope"]!="local_candidate_test":raise ValueError("Site candidate requires local test scope")
        u=urlsplit(t["origin"])
        if u.scheme!="https" or u.hostname!="example.invalid" or u.netloc!=u.hostname or u.path!="/mcp" or u.query or u.fragment:
            raise ValueError("local candidate has only the synthetic example.invalid origin")
    elif t["scope"]!="local_native" or not ident(LOCAL_ORIGIN,t["origin"]):raise ValueError("invalid native origin")
    for key in ("datasets","bundles"):
        if not isinstance(t[key],list) or len(t[key])>4:raise ValueError("invalid target "+key)
    names=set()
    for f in t["datasets"]:
        exact(f,{"name","dataset_id","offset","length","sha256"},"dataset binding")
        if not ident(INPUT_NAME,f["name"]) or f["name"] in names or not ident(HASH,f["dataset_id"]) or not ident(HASH,f["sha256"]) or not uint(f["offset"],0,268435456) or not uint(f["length"],1,262144):
            raise ValueError("invalid dataset binding")
        names.add(f["name"])
    seen=set()
    for b in t["bundles"]:
        exact(b,{"format","dataset_id"},"bundle binding")
        if b["format"] not in ("zip","directory") or not ident(HASH,b["dataset_id"]) or b["dataset_id"] in seen:
            raise ValueError("invalid bundle binding")
        seen.add(b["dataset_id"])
    if t["profile"]==SITE_PROFILE:
        if len(t["bundles"])>3 or sum(b["format"]=="directory" for b in t["bundles"])>1:raise ValueError("invalid Site bundle count")
        # The evidence representation orders the directory first.
        if any(b["format"]=="directory" for b in t["bundles"][1:]):raise ValueError("directory binding must be first")

def compile_stage(req,t):
    stage={"id":"job","code":req["code"]}
    if req["outputs"]:
        stage["outputs"]=req["outputs"]
        if t["profile"]==SITE_PROFILE:
            stage["code"]="_lx_limits="+repr({x["name"]:x["max_bytes"] for x in req["outputs"]})+"\n"+SITE_PREFIX+"\nexec(compile("+repr(req["code"])+", '<lx-portable-job>', 'exec'), globals())\nif _lx_bad or _lx_seen != set(_lx_limits): raise ValueError('missing or invalid named output')\n"
    if t["datasets"]:stage["datasets"]=t["datasets"]
    if t["profile"]==SITE_PROFILE:
        zips=[b["dataset_id"] for b in t["bundles"] if b["format"]=="zip"]
        if zips:stage["dependency_ids"]=zips
        dirs=[b["dataset_id"] for b in t["bundles"] if b["format"]=="directory"]
        if dirs:stage["directory_dependency_id"]=dirs[0]
    else:
        if t["bundles"]:stage["dependencies"]=[{**b,"sha256":b["dataset_id"]} for b in t["bundles"]]
        if req["scratch_bytes"]:stage["scratch_bytes"]=req["scratch_bytes"]
    # Hash original request and the selected binding, so changing either
    # cannot silently reuse a reservation ID. Journal also pins the spec.
    identity=sha(canonical({"request":req,"target":t}))
    spec={"workflow_id":"portable-"+identity[:32],"origin":t["origin"],"runtime_build":t["runtime_build"],"steps":[stage]}
    if t["profile"]==NATIVE_PROFILE:spec["execution_profile"]=NATIVE_PROFILE
    validate(spec)
    return spec

def qualification_match(req,t,verified):
    # Require one probe covering the entire declared operation set on this
    # exact native origin/build/bundle vector and scratch setting. Do not
    # compose individual passes into an untested combined environment.
    wanted=sorted(canonical(x) for x in req["requirements"])
    for q in verified:
        if (q["execution_profile"]==NATIVE_PROFILE and q["origin"]==t["origin"] and
            q["runtime_build"]==t["runtime_build"] and q["bundles"]==t["bundles"] and
            q["scratch_bytes"]==req["scratch_bytes"] and
            sorted(canonical(x) for x in q["requirements"])==wanted):
            return q
    return None

def evaluate(req,t,catalog,verified=()):
    profile=t["profile"];build=t["runtime_build"]
    qualified=qualification_match(req,t,verified) if profile==NATIVE_PROFILE else None
    expected_build=SITE_BUILD if profile==SITE_PROFILE else NATIVE_BUILD
    if build!=expected_build and not qualified:return "unverified_build",[]
    if profile==NATIVE_PROFILE and build_id()!=build:return "native_source_build_changed",[]
    mem=96*1024*1024 if profile==SITE_PROFILE else 512*1024*1024
    if req["minimum_guest_memory_bytes"]>mem:return "guest_memory_limit",[]
    if req["scratch_bytes"] and profile==SITE_PROFILE:return "scratch_unavailable",[]
    wanted=sorted((x["name"],x["sha256"],x["bytes"]) for x in req["inputs"])
    bound=sorted((x["name"],x["sha256"],x["length"]) for x in t["datasets"])
    if wanted!=bound:return "input_binding_mismatch",[]
    if qualified:
        try:compile_stage(req,t)
        except ValueError:return "compiled_request_exceeds_profile_contract",[]
        return "eligible_local_evidence",[{"scope":qualified["scope"],"probe_sha256":qualified["probe_sha256"],
            "job_id":qualified["job_id"],"attempt_id":qualified["attempt_id"],"requirements":qualified["requirements"],
            "verified_outputs":qualified["verified_outputs"]}]
    evidence=[]
    for r in req["requirements"]:
        found=base_evidence(r["operation"],profile,build) if set(r)=={"operation"} else library_evidence(r,profile,build,t["bundles"],catalog)
        if found is None:return "operation_not_verified:"+r["operation"],evidence
        evidence.append({"requirement":r,**found})
    # Base-only probes do not certify arbitrary extra dependency combinations.
    if t["bundles"] and not any("distribution" in r for r in req["requirements"]):
        return "unverified_dependency_combination",evidence
    try:spec=compile_stage(req,t)
    except ValueError:return "compiled_request_exceeds_profile_contract",evidence
    return "eligible_local_evidence",evidence

def select(req,targets,qualification_refs=()):
    # External JSON PASS claims are never accepted. The optional references
    # identify a reviewed probe and the trusted local native job database.
    from native_qualification import load_verified
    verified=load_verified(qualification_refs) if qualification_refs else []
    validate_request(req)
    if not isinstance(targets,list) or not 1<=len(targets)<=16:raise ValueError("invalid target registry")
    for t in targets:validate_target(t)
    registry={t["id"]:t for t in targets}
    if len(registry)!=len(targets) or len({t["origin"] for t in targets})!=len(targets):
        raise ValueError("duplicate target or origin")
    if not set(req["allowed_targets"])<=set(registry):raise ValueError("unknown allowed target")
    catalog=build_catalog()
    considered=[];chosen=None
    # Only the caller's explicitly ordered allowlist controls preference.
    for id_ in req["allowed_targets"]:
        t=registry[id_];reason,evidence=evaluate(req,t,catalog,verified)
        considered.append({"target":id_,"profile":t["profile"],"reason":reason,"evidence":evidence})
        if chosen is None and reason=="eligible_local_evidence":chosen=t
    out={"schema":"lx.portable_plan/v1","request_sha256":sha(canonical(req)),
         "state":"planned" if chosen else "held","considered":considered,
         "hosted_verified":False,"network_calls":0,"automatic_fallback":False}
    if chosen:
        spec=compile_stage(req,chosen)
        out.update(selected_target=chosen["id"],profile=chosen["profile"],target=chosen,
                   workflow=spec,workflow_sha256=sha(canonical(spec)),
                   action=plan(spec,{})["stages"][0])
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("request",type=Path);p.add_argument("targets",type=Path)
    p.add_argument("--qualification",nargs=2,action="append",default=[],metavar=("PROBE_JSON","NATIVE_DB"))
    a=p.parse_args();out=select(load_json(a.request),load_json(a.targets),a.qualification)
    print(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True))
    return 0 if out["state"]=="planned" else 3
if __name__=="__main__":raise SystemExit(main())
