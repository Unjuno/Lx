#!/usr/bin/env python3
"""Opt-in offline HiGHS project requests: stage, dispatch once, and read back."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile
import time

HERE=Path(__file__).resolve().parent
RUNTIME="fa1cddafa25f2c610c376f142ad50513520e096dbc80972b6a4ec51720f49d28"
RUNNER="ee9774e318beb1b8bcf2b1c6ac3809c0661657ad405a4c757bf4d5ed4a9c65ae"
COMPONENTS={
    HERE/"model.py":"c61e676b42aa9ed4ff8320e56d8ac02a6cd8114caafbf95f3605dcd0844ad735",
    HERE/"stdin.mjs":"59eff6c9fcedb5c415be24013ee1e1b319e0bb2628dee17b40a57351d9378150",
    HERE.parent/"lx-job/verify_result.py":"8e31d5269d70c17c7bf3c5a503fb1b93cf412f84010ac315eae060864b7f8344",
    HERE.parent/"lx-job/job.py":"1c2636987a155bcaf0c09758b3f4a23d0ead27c55ed9b95acc979b8586e77353",
}
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
HEX=re.compile(r"[a-f0-9]{64}\Z")

def guard(ok,msg):
    if not ok:raise ValueError(msg)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def read(path,limit):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        guard(stat.S_ISREG(os.fstat(fd).st_mode),"expected a regular file")
        with os.fdopen(fd,"rb",closefd=False) as f:b=f.read(limit+1)
    finally:
        os.close(fd)
    guard(len(b)<=limit,"file exceeds offline budget")
    return b

def obj(path):
    return json.loads(read(path,16384))

def sync_dir(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)

def write(path,value):
    with path.open("xb") as f:f.write(value);f.flush();os.fsync(f.fileno())
    sync_dir(path.parent)

def encoded(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()

def context(project,reqid,create=False):
    guard(ID.fullmatch(reqid) is not None,"invalid request ID")
    root=project.resolve(strict=True)
    guard(root.is_dir(),"project must be a directory")
    for name in (".lx-offline","highs-c-api","requests"):
        root=root/name
        if create:root.mkdir(mode=0o700,exist_ok=True);sync_dir(root.parent)
        if root.exists() or root.is_symlink():guard(root.is_dir() and not root.is_symlink(),"unsafe project state path")
    path=root/reqid
    if path.exists() or path.is_symlink():guard(path.is_dir() and not path.is_symlink(),"unsafe request path")
    return path

def components():
    for path,sha in COMPONENTS.items():guard(digest(read(path,131072))==sha,"verifier dependency changed: "+path.name)
    guard(digest(read(HERE/"run_job.mjs",131072))==RUNNER,"runner changed")
    spec=importlib.util.spec_from_file_location("bounded_project_model",HERE/"model.py")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def input_check(model,cert):
    c=components()
    frame=c.pack(model)
    if cert is not None:
        data=json.loads(cert,parse_float=c.cert.Decimal,parse_constant=c.cert.bad_constant,object_pairs_hook=c.cert.unique)
        c.cert.check_proof(c.cert.load_model(model),data,digest(model))
    return frame

def snapshots(path,request):
    mod=read(path/"model.json",32768)
    proof=read(path/"certificate.json",131072) if request["proof_sha256"] is not None else None
    guard(digest(mod)==request["model_sha256"] and
          (digest(proof) if proof is not None else None)==request["proof_sha256"],"immutable input changed")
    frame=input_check(mod,proof)
    guard(digest(frame)==request["frame_sha256"],"canonical data frame changed")
    return mod,proof

def request_record(path):
    request=obj(path/"request.json")
    guard(set(request)=={"schema","request_id","model_sha256","proof_sha256","frame_sha256","runtime","runner"} and
          request["schema"]=="lx.offline.highs.request.v1" and request["request_id"]==path.name and
          request["runtime"]==RUNTIME and request["runner"]==RUNNER and
          all(isinstance(request[x],str) and HEX.fullmatch(request[x]) for x in ("model_sha256","frame_sha256")) and
          (request["proof_sha256"] is None or isinstance(request["proof_sha256"],str) and HEX.fullmatch(request["proof_sha256"])),
          "invalid request metadata")
    return request

def stage(project,reqid,model,certificate=None):
    raw=read(model,32768);proof=read(certificate,131072) if certificate is not None else None
    frame=input_check(raw,proof)
    path=context(project,reqid,create=True)
    request={"schema":"lx.offline.highs.request.v1","request_id":reqid,"model_sha256":digest(raw),
             "proof_sha256":digest(proof) if proof is not None else None,"frame_sha256":digest(frame),
             "runtime":RUNTIME,"runner":RUNNER}
    if not path.exists():
        with tempfile.TemporaryDirectory(prefix=".stage-",dir=path.parent) as tmp:
            private=Path(tmp)/"request"; private.mkdir(mode=0o700)
            write(private/"model.json",raw)
            if proof is not None:write(private/"certificate.json",proof)
            write(private/"request.json",encoded(request))
            try:os.rename(private,path);sync_dir(path.parent)
            except OSError:
                if not path.is_dir() or path.is_symlink():raise
    guard(request_record(path)==request,"request ID already binds different inputs")
    snapshots(path,request)
    return {"request_id":reqid,"state":status(project,reqid)["state"],"frame_sha256":request["frame_sha256"]}

def status(project,reqid,include=False):
    path=context(project,reqid)
    s={"request_id":reqid,"state":"not_found"}
    if not path.exists():return s
    s["state"]="unknown"
    try:
        req=request_record(path)
        model,cert_bytes=snapshots(path,req)
        claim=path/"claimed.json"
        run=path/"guest"
        if not claim.exists():
            if not run.exists():s["state"]="queued"
            return s
        c=obj(claim)
        guard(c["request_sha256"]==digest(read(path/"request.json",16384)),"claim does not match request")
        if not run.is_dir() or run.is_symlink() or not (run/"terminal.json").exists():return s
        t=obj(run/"terminal.json");start_bytes=read(run/"started.json",16384);start=json.loads(start_bytes)
        guard(t["started_sha256"]==digest(start_bytes) and
              (start["artifact"],start["launcher_sha256"],start["model_sha256"],start["proof_sha256"],start["frame_sha256"])==
              (RUNTIME,RUNNER,req["model_sha256"],req["proof_sha256"],req["frame_sha256"]),"runner identity differs")
        if t["state"]=="failed" and t["instances"]==1:
            s.update(state="failed",exit=t["exit"])
            return s
        if t["state"]!="pass":return s
        guard(t["instances"]==1 and t["exit"]==0 and t["err"] is None and t["timeout"] is False,"invalid pass")
        out=read(run/"stdout.jsonl",3500);err=read(run/"stderr.log",2000)
        guard(digest(out)==t["stdout_sha256"] and err==b"" and digest(err)==t["stderr_sha256"],"output identity differs")
        m=components()
        result=json.loads(out,parse_float=m.cert.Decimal,parse_constant=m.cert.bad_constant,object_pairs_hook=m.cert.unique)
        proof=(json.loads(cert_bytes,parse_float=m.cert.Decimal,parse_constant=m.cert.bad_constant,
                          object_pairs_hook=m.cert.unique) if cert_bytes is not None else None)
        verified=m.verify(model,result,proof)
        guard(verified==t["verified"],"independent readback mismatch")
        if verified["optimal"]: s["state"]="optimal_certified"
        elif verified["infeasible"]:s["state"]="infeasible_certified"
        elif verified["feasible"] and proof is None:s["state"]="feasible_uncertified"
        else:raise ValueError("unsupported result")
        s["verified"]=verified
        if include:s["stdout_json"]=out.decode("utf-8")
    except (ValueError,TypeError,KeyError,OSError):
        s["state"]="unknown"
    return s

def launch(path,artifact):
    proof=path/"certificate.json"
    cmd=["node","--wasm-max-mem-pages=1536",str(HERE/"run_job.mjs"),str(artifact),"run",
         str(path/"model.json"),str(proof) if proof.exists() else "-",str(path/"guest")]
    subprocess.run(cmd,timeout=35,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False)

def execute(project,reqid,artifact,*,dispatch=launch):
    path=context(project,reqid)
    previous=status(project,reqid)
    if previous["state"]!="queued":return previous
    p=artifact.resolve(strict=True)
    guard(digest(read(p,8*1024*1024))==RUNTIME,"wrong WASI artifact")
    request=request_record(path);snapshots(path,request)
    claim={"request_sha256":digest(read(path/"request.json",16384)),"utc_ns":time.time_ns()}
    try:write(path/"claimed.json",encoded(claim))
    except FileExistsError:return status(project,reqid)
    # Claim is fsynced before the sole dispatch. Even failures before a guest starts are conservative.
    try:dispatch(path,p)
    except (OSError,subprocess.SubprocessError):pass
    return status(project,reqid)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project",type=Path,default=Path.cwd())
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("stage","run","status","result"):
        q=sub.add_parser(name);q.add_argument("request_id")
        if name=="stage":q.add_argument("model",type=Path);q.add_argument("--certificate",type=Path)
        if name=="run":q.add_argument("wasm",type=Path)
    a=p.parse_args()
    if a.command=="stage":out=stage(a.project,a.request_id,a.model,a.certificate)
    elif a.command=="run":out=execute(a.project,a.request_id,a.wasm)
    else:out=status(a.project,a.request_id,include=a.command=="result")
    print(json.dumps(out,sort_keys=True))

if __name__=="__main__":main()
