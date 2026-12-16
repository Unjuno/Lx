"""One explicitly approved compile stage; never resumes an unresolved start."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import signal
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
K=runpy.run_path(str(HERE/"checkpoint-native.py"))
REQ=K["require"]
WIRE=K["wire"]
SHA=K["sha"]
FILEHASH=K["filehash"]
READDOC=K["read_document"]
PLAN_SHA="827f505ad6620aea37663fd5172e83c4f0364932902badea795bd4b983f062a4"
SDK_VERIFIER="c0942f03c0499e7c46378f9ad2c3d57b9094f2153d4e1da6a55b160814702db7"
CLANG="061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea"
MAX_SECONDS=120
STAGE_BUDGET_KIB=512*1024
RAM_BUDGET_KIB=2*1024*1024
GIT=re.compile(r"[0-9a-f]{40}\Z")
H=re.compile(r"[0-9a-f]{64}\Z")

def write_once(path, value):
    b=WIRE(value)
    with path.open("xb") as f:
        f.write(b)
        f.flush()
        os.fsync(f.fileno())
    fd=os.open(path.parent,os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)

def check_go(go, plan_sha, stage, starts, now):
    REQ(set(go)=={"series","stage","plan","start","previous","expires_utc","a4_disposition",
                  "state"},"unexpected authorization fields")
    REQ(go["state"]=="approved" and go["a4_disposition"]=="original-stop-proven-externally",
        "unresolved A4 cannot be replayed")
    REQ(isinstance(go["series"],str) and re.fullmatch(r"xgb-[0-9A-Za-z-]{6,64}",go["series"])
        and "a4" not in go["series"].lower(),"fresh independent series required")
    REQ(type(go["stage"]) is int and go["stage"]==stage and go["plan"]==plan_sha,
        "authorization mismatch")
    REQ(isinstance(go["start"],str) and GIT.fullmatch(go["start"])
        and go["start"] not in starts,"duplicate or invalid start")
    REQ(type(go["expires_utc"]) is int and now<go["expires_utc"]<=now+720,
        "expired or unbounded authorization")
    REQ(isinstance(go["previous"],list) and len(go["previous"])==stage,
        "missing preceding released stage receipts")
    for i,x in enumerate(go["previous"]):
        REQ(isinstance(x,dict) and set(x)=={"stage","start","remote_terminal","receipt_sha256",
                                             "checkpoint_terminal_sha256","bundle_sha256","state"},
            "bad prior release binding")
        REQ(type(x["stage"]) is int and x["stage"]==i and x["state"]=="released"
            and isinstance(x["start"],str) and GIT.fullmatch(x["start"])
            and isinstance(x["remote_terminal"],str) and GIT.fullmatch(x["remote_terminal"])
            and all(isinstance(x[k],str) and H.fullmatch(x[k]) for k in
                    ("receipt_sha256","checkpoint_terminal_sha256","bundle_sha256")),
            "invalid or unresolved predecessor")
    ids=[row["start"] for row in go["previous"]]+[go["start"]]
    REQ(len(set(ids))==len(ids),"duplicate START across stages")

def verify_previous(go, receipts_root, plan, plan_sha):
    """Independently verify each sealed bundle against trusted GitHub readback digests."""
    for x in go["previous"]:
        p=receipts_root/f"stage-{x['stage']:02d}.json"
        arc=receipts_root/f"stage-{x['stage']:02d}.zip"
        receipt=READDOC(p,x["receipt_sha256"])
        REQ(receipt["bundle_sha256"]==x["bundle_sha256"],"preceding bundle SHA disagrees")
        K["recover"](plan,plan_sha,x["stage"],x["start"],x["checkpoint_terminal_sha256"],
                     receipt,arc,None)

def actual_exec(argv, root, log, timeout):
    env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TMPDIR":str(root)}
    with log.open("xb") as out:
        p=subprocess.Popen(argv, cwd=root, env=env, stdin=subprocess.DEVNULL,
                           stdout=out,stderr=subprocess.STDOUT,start_new_session=True)
        try:
            rc=p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(p.pid,signal.SIGKILL)
            p.wait(timeout=10)  # Cannot prove stop if this raises. No successful terminal.
            rc=124
        out.flush()
        os.fsync(out.fileno())
    return rc

def record_stage(plan,plan_sha,go,stage,source,probe,sdk,project,runner=actual_exec,
                 monotonic=time.monotonic, seconds=MAX_SECONDS, post_verify=None):
    """Atomic START publication precedes all calls; unknown exceptions leave it unresolved."""
    exists=project/"terminal.json"
    REQ(not project.exists() and not exists.exists(),"stage already opened; no repeated launch")
    project.mkdir()
    write_once(project/"start.json",{"start":go["start"],"series":go["series"],"stage":stage,
                                    "plan":plan_sha,"state":"started"})
    objroot=project/"objects"; objroot.mkdir()
    ends=monotonic()+seconds
    flags=[a.replace("<SDK>",str(sdk)).replace("<SRC>",str(source)) for a in plan["flags"]]
    seen=[]
    for row in plan["stages"][stage]:
        name=row["id"]
        code=probe if row["source"]=="legacy_probe.cc" else K["within"](source,row["source"])
        if FILEHASH(code)!=row["source_sha256"]:
            write_once(project/"failure.json",{"exit":97,"unit":name,"reason":"changed input",
                "start":go["start"],"stage":stage,"plan":plan_sha,"state":"failed"})
            return 97
        remaining=ends-monotonic()
        if remaining<=0:
            write_once(project/"failure.json",{"exit":124,"unit":name,"reason":"stage deadline",
                "start":go["start"],"stage":stage,"plan":plan_sha,"state":"failed"})
            return 124
        out=objroot/name
        argv=[str(sdk/"bin/clang++"),*flags,"-c",str(code),"-o",str(out)]
        rc=runner(argv,project,project/(name+".log"),remaining)
        if rc!=0:
            write_once(project/"failure.json",{"exit":rc,"unit":name,"reason":"compiler terminal",
                "start":go["start"],"stage":stage,"plan":plan_sha,"state":"failed"})
            return rc
        try:
            data=K["read_objects"](objroot,[row])[name]
        except (OSError,ValueError):
            write_once(project/"failure.json",{"exit":97,"unit":name,"reason":"invalid compiler object",
                "start":go["start"],"stage":stage,"plan":plan_sha,"state":"failed"})
            return 97
        obj={"id":name,"bytes":len(data),"sha256":SHA(data)}
        with out.open("rb") as f: os.fsync(f.fileno())
        write_once(project/(name+".json"),obj)
        seen.append(obj)
    names=[row["id"] for row in plan["stages"][stage]]
    REQ(sorted(x.name for x in objroot.iterdir())==names,"extra or missing native object")
    checked=K["read_objects"](objroot,plan["stages"][stage])
    REQ([{"id":name,"bytes":len(b),"sha256":SHA(b)} for name,b in checked.items()]==seen,
        "completed object changed before sealing")
    if post_verify is not None:
        post_verify()
    terminal=project/"terminal.json"
    write_once(terminal,{"exit":0,"plan":plan_sha,"stage":stage,"start":go["start"],
                         "state":"success","units":names})
    bundle=project/"checkpoint.zip"
    receipt=K["snapshot"](plan,plan_sha,stage,objroot,go["start"],terminal,bundle)
    REQ(receipt["objects"]==seen,"seal differs from completed objects")
    with bundle.open("rb") as f: os.fsync(f.fileno())
    write_once(project/"checkpoint.json",receipt)
    K["recover"](plan,plan_sha,stage,go["start"],FILEHASH(terminal),receipt,bundle,None)
    return 0

def resources(path):
    d=shutil.disk_usage(path).free//1024
    with open("/proc/meminfo") as f:
        ram=next(int(x.split()[1]) for x in f if x.startswith("MemAvailable:"))
    REQ(d>=STAGE_BUDGET_KIB and ram>=RAM_BUDGET_KIB,"scratch/RAM preflight failed")

def main():
    a=argparse.ArgumentParser()
    for n in ("plan","approval","source","manifest","probe","tus","sdk","sdk_archive",
              "prior_receipts","journal"):
        a.add_argument(n,type=Path)
    a.add_argument("approval_sha")
    a.add_argument("stage",type=int)
    x=a.parse_args()
    REQ(os.environ.get("LX_XGB_CHECKPOINT_GO")=="yes","no explicit native-stage GO")
    plan=READDOC(x.plan,PLAN_SHA)
    REQ(0<=x.stage<len(plan["stages"]),"invalid stage")
    go=READDOC(x.approval,x.approval_sha)
    journal=x.journal.resolve()
    check_go(go,PLAN_SHA,x.stage,set(),time.time())
    project=journal/(go["series"]+"-stage-"+str(x.stage).zfill(2))
    REQ(not project.exists(),"stage already opened; no repeated launch")
    resources(journal)
    source=x.source.resolve(); sdk=x.sdk.resolve()
    def verify_inputs():
        current=K["make_plan"](source,x.manifest,x.probe,x.tus)
        REQ(WIRE(current)==x.plan.read_bytes(),"pinned source or commands changed")

    verify_inputs()
    verify_previous(go,x.prior_receipts,plan,PLAN_SHA)
    REQ(FILEHASH(x.sdk_archive)==plan["sdk_archive"]
        and FILEHASH(HERE/"verify-sdk-extract.py")==SDK_VERIFIER
        and FILEHASH(sdk/"bin/clang-23")==CLANG
        and (sdk/"bin/clang++").resolve()==(sdk/"bin/clang-23").resolve(),"unexpected SDK or compiler")
    subprocess.run([sys.executable,"-B",str(HERE/"verify-sdk-extract.py"),str(x.sdk_archive),str(sdk)],
                   check=True,timeout=90)
    now=time.time()
    check_go(go,PLAN_SHA,x.stage,set(),now)
    verify_inputs()
    resources(journal)
    return record_stage(plan,PLAN_SHA,go,x.stage,source,x.probe.resolve(),sdk,project,
                        seconds=min(MAX_SECONDS,go["expires_utc"]-now),post_verify=verify_inputs)
if __name__=="__main__": sys.exit(main())
