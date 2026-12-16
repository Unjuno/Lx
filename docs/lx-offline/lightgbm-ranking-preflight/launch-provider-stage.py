"""Single explicitly admitted LightGBM provider stage. Never launches a guest."""
import argparse
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import signal
import subprocess
import sys
import tarfile
import time
import zipfile

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/"provider-plan.py"))
require=P["check"]
sha=P["sha"]
fsha=P["file_sha"]
wire=P["canonical"]
MANIFEST_SHA="7a2c37d0fa37294e1c66f2b81a9b65d3be9411e22ceb13a4d0cdb8172430e896"
SDK_VERIFIER="c0942f03c0499e7c46378f9ad2c3d57b9094f2153d4e1da6a55b160814702db7"
SDK_NAME="wasi-sdk-34.0-x86_64-linux"
LGB_NAME="lightgbm-4.6.0"
MAX_OBJECT=16<<20
MAX_BUNDLE=32<<20
MAGIC=b"\0asm\1\0\0\0"
H=re.compile(r"[0-9a-f]{64}\Z")
COMMIT=re.compile(r"[0-9a-f]{40}\Z")

def valid(v,pat): return isinstance(v,str) and pat.fullmatch(v) is not None

def read_json(file,digest):
    require(valid(digest,H) and 0<file.stat().st_size<=1<<20,"document size or digest format")
    raw=file.read_bytes()
    require(sha(raw)==digest,"untrusted receipt/document digest")
    obj=json.loads(raw)
    require(wire(obj)==raw,"noncanonical document")
    return obj

def put_new(file,data):
    with file.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    fd=os.open(file.parent,os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)

def entries(plan,n):
    require(type(n) is int and 0<=n<len(plan["bounded_rebuild_stages"]),"stage out of range")
    idx={row["path"]:row for row in plan["required_in_python_link_order"]}
    names=plan["bounded_rebuild_stages"][n]
    require(1<=len(names)<=8 and len(set(names))==len(names),"invalid stage provider set")
    return [idx[x] for x in names]

def safe(root,path):
    dest=root/path
    require(not Path(path).is_absolute() and ".." not in Path(path).parts
            and dest.resolve().is_relative_to(root.resolve()) and not dest.is_symlink(),
            "provider path escaped authorized directory")
    return dest

def approval(go,manifest_sha,n,now):
    require(set(go)=={"series","manifest","stage","start","previous","expires","state"}
            and go["manifest"]==manifest_sha and go["state"]=="approved"
            and type(go["stage"]) is int and go["stage"]==n,"missing or mismatched approval")
    require(isinstance(go["series"],str) and re.fullmatch(r"lightgbm-providers-[a-z0-9-]{4,40}",go["series"]),
            "bad build series ID")
    require(valid(go["start"],COMMIT) and type(go["expires"]) is int and now<go["expires"]<=now+720,
            "missing exact START or expired approval")
    require(isinstance(go["previous"],list) and len(go["previous"])==n,"missing prior releases")
    starts={go["start"]}
    for i,obj in enumerate(go["previous"]):
        require(isinstance(obj,dict) and set(obj)=={"state","stage","start","remote_terminal",
                 "terminal_sha256","bundle_sha256","receipt_sha256"},"bad previous receipt binding")
        require(type(obj["stage"]) is int and obj["stage"]==i and obj["state"]=="released"
                and valid(obj["start"],COMMIT) and valid(obj["remote_terminal"],COMMIT)
                and all(valid(obj[k],H) for k in ("terminal_sha256","bundle_sha256","receipt_sha256"))
                and obj["start"] not in starts,"incomplete, unresolved or duplicate previous stage")
        starts.add(obj["start"])

def validate_object(path,data,row):
    b=path.read_bytes() if data is None else data
    require(8<=len(b)<=MAX_OBJECT and b.startswith(MAGIC) and sha(b)==row["object_sha256"],
            "provider does not match historical object pin: "+row["path"])
    return b

def restore(plan,manifest_sha,series,n,meta,bundle,to=None):
    expected=entries(plan,n)
    require(set(meta)=={"format","manifest","series","stage","start","terminal_sha256",
                       "bundle_sha256","bundle_bytes","objects"}
            and meta["format"]=="lx-lightgbm-provider-checkpoint-1"
            and meta["manifest"]==manifest_sha and meta["series"]==series and meta["stage"]==n
            and valid(meta["start"],COMMIT) and valid(meta["terminal_sha256"],H),"wrong receipt scope")
    names=[r["path"] for r in expected]
    require([r["path"] for r in meta["objects"]]==names
            and 0<meta["bundle_bytes"]<=MAX_BUNDLE+65536
            and bundle.stat().st_size==meta["bundle_bytes"],"bad receipt object list or bundle bounds")
    raw=bundle.read_bytes()
    require(sha(raw)==meta["bundle_sha256"],"bundle digest mismatch")
    stored=[]
    with zipfile.ZipFile(io.BytesIO(raw),"r") as z:
        require(z.namelist()==names,"missing, extra, or reordered object")
        for item,row,entry in zip(z.infolist(),meta["objects"],expected,strict=True):
            require(set(row)=={"path","bytes","sha256"} and item.compress_type==zipfile.ZIP_STORED
                    and item.file_size==item.compress_size==row["bytes"]
                    and 8<=row["bytes"]<=MAX_OBJECT and row["sha256"]==entry["object_sha256"],
                    "unapproved object metadata")
            stored.append((item.filename,validate_object(None,z.read(item),entry)))
    require(sum(len(x[1]) for x in stored)<=MAX_BUNDLE,"stage byte cap")
    if to is not None:
        to.mkdir()
        for name,raw in stored:
            p=safe(to,name)
            p.parent.mkdir(parents=True,exist_ok=True)
            put_new(p,raw)
    return len(stored)

def prior(plan,manifest_sha,go,receipts):
    for binding in go["previous"]:
        n=binding["stage"]
        doc=read_json(receipts/f"stage-{n:02d}.json",binding["receipt_sha256"])
        require(doc["start"]==binding["start"] and doc["terminal_sha256"]==binding["terminal_sha256"]
                and doc["bundle_sha256"]==binding["bundle_sha256"],"preceding remote receipt disagrees")
        restore(plan,manifest_sha,go["series"],n,doc,receipts/f"stage-{n:02d}.zip")

def run_proc(argv,cwd,log,wall):
    with log.open("xb") as f:
        child=subprocess.Popen(argv,cwd=cwd,env={"LC_ALL":"C","TZ":"UTC","TMPDIR":"."},
                               stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,
                               start_new_session=True)
        try: rc=child.wait(timeout=wall)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(ProcessLookupError): os.killpg(child.pid,signal.SIGKILL)
            child.wait(timeout=10)   # A lost process is not a terminal success.
            rc=124
        f.flush()
        os.fsync(f.fileno())
    return rc

def write_bundle(stage, objects):
    buf=io.BytesIO()
    require(sum(len(b) for _,b in objects)<=MAX_BUNDLE,"stage byte cap")
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_STORED) as z:
        for name,b in objects: z.writestr(zipfile.ZipInfo(name),b)
    raw=buf.getvalue()
    put_new(stage/"providers.zip",raw)
    return len(raw),sha(raw)

def run_stage(plan,manifest_sha,go,n,stage,prepare,runner=run_proc,seconds=150):
    require(not stage.exists(),"already opened stage, cannot replay")
    stage.mkdir()
    ident={"manifest":manifest_sha,"series":go["series"],"stage":n,"start":go["start"]}
    put_new(stage/"started.json",wire(dict(ident,state="started")))
    root=prepare(stage)
    deadline=time.monotonic()+seconds
    acknowledged=[]
    rows=entries(plan,n)
    for i,row in enumerate(rows):
        cwd=safe(stage,row["cwd"]); cwd.mkdir(parents=True,exist_ok=True)
        output=safe(root,row["path"])
        require(not output.exists(),"unexpected pre-existing object")
        wall=deadline-time.monotonic()
        rc=124 if wall<=0 else runner(row["argv"],cwd,stage/f"provider-{i:02d}.log",min(wall,65))
        if rc:
            put_new(stage/"failure.json",wire(dict(ident,state="failed",exit=rc,provider=row["path"])))
            return rc
        try:
            require(output.is_file() and output.stat().st_size<=MAX_OBJECT,"missing or oversized object")
            data=validate_object(output,None,row)
        except (OSError,ValueError):
            put_new(stage/"failure.json",wire(dict(ident,state="failed",exit=97,provider=row["path"],
                                                   reason="missing or mismatched historical bytes")))
            return 97
        with output.open("rb") as f: os.fsync(f.fileno())
        receipt={"path":row["path"],"sha256":sha(data),"bytes":len(data)}
        put_new(stage/f"object-{i:02d}.json",wire(receipt))
        acknowledged.append(receipt)
    final=[]
    for row,witness in zip(rows,acknowledged,strict=True):
        f=safe(root,row["path"])
        require(f.stat().st_size==witness["bytes"],"object altered before sealing")
        data=validate_object(f,None,row)
        require(sha(data)==witness["sha256"],"object altered before sealing")
        final.append((row["path"],data))
    length,digest=write_bundle(stage,final)
    terminal=wire(dict(ident,state="success",exit=0,object_count=len(final),bundle_sha256=digest))
    meta=dict(ident,format="lx-lightgbm-provider-checkpoint-1",bundle_bytes=length,
              bundle_sha256=digest,terminal_sha256=sha(terminal),objects=acknowledged)
    require(restore(plan,manifest_sha,go["series"],n,meta,stage/"providers.zip")==len(final),
            "sealed checkpoint did not verify")
    put_new(stage/"terminal.json",terminal)
    put_new(stage/"checkpoint.json",wire(meta))
    return 0

def main():
    p=argparse.ArgumentParser()
    for name in ("manifest","approval","source_archive","sdk_archive","sdk","prior_receipts","out"):
        p.add_argument(name,type=Path)
    p.add_argument("approval_sha")
    p.add_argument("stage",type=int)
    a=p.parse_args()
    require(os.environ.get("LX_LIGHTGBM_PROVIDER_STAGE_GO")=="yes","missing explicit native stage GO")
    plan=read_json(a.manifest,MANIFEST_SHA)
    entries(plan,a.stage)
    go=read_json(a.approval,a.approval_sha)
    approval(go,MANIFEST_SHA,a.stage,time.time())
    dest=a.out.resolve()/(go["series"]+f"-stage-{a.stage:02d}")
    require(not dest.exists(),"already opened stage, cannot replay")
    require(shutil.disk_usage(a.out).free>=512<<20,"insufficient guarded scratch")
    with open("/proc/meminfo") as f:
        ram=next(int(x.split()[1]) for x in f if x.startswith("MemAvailable:"))
    require(ram>=2*1024*1024,"insufficient available memory")
    require(P["make_plan"](a.source_archive,a.sdk_archive)==plan,"provider source/SDK plan differs")
    prior(plan,MANIFEST_SHA,go,a.prior_receipts)
    verifier=HERE/"verify-sdk-extract.py"
    require(fsha(verifier)==SDK_VERIFIER,"SDK verification recipe differs")
    subprocess.run([sys.executable,"-B",str(verifier),str(a.sdk_archive),str(a.sdk)],
                   check=True,timeout=90)
    now=time.time()
    approval(go,MANIFEST_SHA,a.stage,now)
    def prepare(stage):
        root=stage/"object-v2"
        root.mkdir()
        (root/SDK_NAME).symlink_to(a.sdk.resolve(),target_is_directory=True)
        with tarfile.open(a.source_archive,"r:gz") as tar:
            tar.extractall(root,filter="data")
        put_new(stage/"serial_network_wasip1.cc",(HERE/"serial_network_wasip1.cc").read_bytes())
        for unit in entries(plan,a.stage):
            loc=stage/unit["source"] if unit["source"]=="serial_network_wasip1.cc" else root/unit["source"]
            require(fsha(loc)==unit["source_sha256"],"source changed before launch")
        return root
    return run_stage(plan,MANIFEST_SHA,go,a.stage,dest,prepare,seconds=min(150,go["expires"]-now))

if __name__=="__main__": sys.exit(main())
