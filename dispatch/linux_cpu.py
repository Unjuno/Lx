"""Explicit local Linux CPU profile for operator-reviewed scientific programs.

Run only trusted local source. Namespace and per-process limits are additional
containment, not a security certification for hostile or multi-tenant code.
No remote API, automatic routing, retries, dependency installation or secrets.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import subprocess
import tempfile
import time
import uuid

from linux_cpu_setup import verify_home, sha, canonical
from native_engine import FRAME, decode_outputs, wrapper

PROFILE="linux-cpu-v1"
SOURCE_MAX=16384
MAX_IO=262144
MAX_FILE=16*1024*1024
MEMORY=4*1024**3  # per-process virtual address space, NOT aggregate RSS
CPU_SECONDS=60
WALL_SECONDS=90
TMP_BYTES=64*1024**2
CAPTURE_BYTES=2*1024**2
NAME=re.compile(r"[a-z0-9][a-z0-9_-]{0,31}")
REQUEST=re.compile(r"[A-Za-z0-9_-]{1,80}")
HASH=re.compile(r"[0-9a-f]{64}")
JOB=re.compile(r"[0-9a-f]{32}")
RETAINED_MAX=512
PYTHON="/usr/bin/python3.12"
BWRAP="/usr/bin/bwrap"
PRLIMIT="/usr/bin/prlimit"

def digest(b):return hashlib.sha256(b).hexdigest()
def match(rx,x):return isinstance(x,str) and rx.fullmatch(x) is not None
def integer(x,a,b):return type(x) is int and a<=x<=b

def identity(home):
    installation=verify_home(home)
    binaries={p:sha(p) for p in (PYTHON,BWRAP,PRLIMIT)}
    sources={n:sha(Path(__file__).with_name(n)) for n in ("linux_cpu_setup.py","linux_cpu.py","native_engine.py")}
    details={"installation":installation,"host_binaries":binaries,"adapter_sources":sources,
             "profile":PROFILE,"limits":{"source_bytes":SOURCE_MAX,"input_bytes_each":MAX_FILE,
             "input_count":4,"output_bytes_each":MAX_IO,"output_count":4,"address_space_bytes_per_process":MEMORY,
             "cpu_seconds_per_process":CPU_SECONDS,"wall_seconds":WALL_SECONDS,"scratch_bytes":TMP_BYTES,
             "capture_file_bytes":CAPTURE_BYTES,"retained_jobs":RETAINED_MAX},
             "network_namespace":"isolated","trusted_local_code_only":True,"aggregate_memory_cap":False}
    return digest(canonical(details).encode()),details

def bounded_read(path,limit):
    fd=os.open(path,os.O_RDONLY|getattr(os,"O_NONBLOCK",0)|getattr(os,"O_CLOEXEC",0))
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):raise ValueError("regular file required")
        with os.fdopen(fd,"rb",closefd=False) as f:data=f.read(limit+1)
    finally:os.close(fd)
    if not 1<=len(data)<=limit:raise ValueError("file exceeds size contract")
    return data

def validate(req,base):
    if not isinstance(req,dict) or set(req)!={"execution_profile","origin","runtime_build","request_id","source","source_sha256","inputs","outputs"}:
        raise ValueError("invalid request fields")
    if not match(REQUEST,req["request_id"]) or not match(HASH,req["source_sha256"]) or not isinstance(req["source"],str):
        raise ValueError("invalid request identity")
    code=bounded_read(base/req["source"],SOURCE_MAX)
    if digest(code)!=req["source_sha256"] or b"\0" in code:raise ValueError("source SHA-256 mismatch or invalid source")
    text=code.decode("utf-8")
    if not text.strip():raise ValueError("empty source")
    data={};names=set()
    if not isinstance(req["inputs"],list) or len(req["inputs"])>4:raise ValueError("invalid input count")
    manifest=[]
    for x in req["inputs"]:
        if not isinstance(x,dict) or set(x)!={"name","path","sha256"} or not match(NAME,x["name"]) or x["name"] in names or not match(HASH,x["sha256"]) or not isinstance(x["path"],str):
            raise ValueError("invalid input reference")
        names.add(x["name"]);raw=bounded_read(base/x["path"],MAX_FILE)
        if digest(raw)!=x["sha256"]:raise ValueError("input SHA-256 mismatch")
        data[x["name"]]=raw;manifest.append({"name":x["name"],"sha256":x["sha256"],"bytes":len(raw)})
    specs=req["outputs"];names=set()
    if not isinstance(specs,list) or len(specs)>4:raise ValueError("invalid output count")
    for s in specs:
        if not isinstance(s,dict) or set(s)!={"name","max_bytes"} or not match(NAME,s["name"]) or s["name"] in names or not integer(s["max_bytes"],1,MAX_IO):
            raise ValueError("invalid output declaration")
        names.add(s["name"])
    return text,data,specs,manifest

def sandbox_command(packages,work):
    # Mount only the interpreter, trusted system libraries and verified
    # package tree. No /home, host /tmp, repository, token or host /proc mount.
    # Refuse if namespace setup is unavailable; no unsandboxed fallback.
    cmd=[PRLIMIT,f"--as={MEMORY}:{MEMORY}",f"--cpu={CPU_SECONDS}:{CPU_SECONDS+2}",
         f"--fsize={CAPTURE_BYTES}:{CAPTURE_BYTES}","--nofile=256:256","--core=0:0","--",
         BWRAP,"--unshare-all","--unshare-user","--disable-userns","--die-with-parent",
         "--new-session","--cap-drop","ALL","--clearenv","--ro-bind","/usr/lib","/usr/lib",
         "--ro-bind","/usr/lib64","/usr/lib64","--symlink","usr/lib","/lib","--symlink","usr/lib64","/lib64",
         "--ro-bind",PYTHON,PYTHON,"--proc","/proc","--dev","/dev",
         "--size",str(TMP_BYTES),"--tmpfs","/tmp","--ro-bind",str(packages),"/packages",
         "--ro-bind",str(work),"/work","--chdir","/tmp"]
    for k,v in {"HOME":"/tmp","TMPDIR":"/tmp","LANG":"C.UTF-8","OPENBLAS_NUM_THREADS":"1",
                "OMP_NUM_THREADS":"1","MKL_NUM_THREADS":"1","NUMEXPR_NUM_THREADS":"1",
                "CUDA_VISIBLE_DEVICES":"","JAX_PLATFORMS":"cpu","XLA_FLAGS":"--xla_cpu_multi_thread_eigen=false"}.items():
        cmd+=["--setenv",k,v]
    return cmd+["--",PYTHON,"-I","-S","-B","/work/launcher.py"]

def execute(home,code,inputs,specs):
    with tempfile.TemporaryDirectory(prefix="lx-cpu-") as tmp:
        root=Path(tmp);work=root/"work";work.mkdir(mode=0o700)
        for name,data in inputs.items():(work/("input-"+name+".bin")).write_bytes(data)
        (work/"program.py").write_text(wrapper(code,specs),encoding="utf-8")
        source="import sys\nsys.path.insert(0,'/packages')\nwith open('/work/program.py', encoding='utf-8') as _lx_f: _lx_source=_lx_f.read()\nexec(compile(_lx_source, '<lx-linux-job>', 'exec'), globals())\n"
        (work/"launcher.py").write_text(source,encoding="utf-8")
        cmd=sandbox_command(Path(home).resolve()/"packages",work)
        start=time.monotonic()
        # File-backed capture is bounded by RLIMIT_FSIZE, and avoids an
        # unbounded host pipe/read. The guest cannot open the host output paths.
        with (root/"stdout").open("w+b") as out,(root/"stderr").open("w+b") as err:
            child=subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=out,stderr=err,
                                   env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8"},close_fds=True)
            try:rc=child.wait(timeout=WALL_SECONDS)
            except subprocess.TimeoutExpired:
                child.kill();child.wait()
                # Conservatively hold the ledger; do not claim verified stop
                # from a timeout/kill alone or retry another process.
                raise RuntimeError("wall timeout; execution outcome held")
            out.seek(0);raw=out.read(CAPTURE_BYTES+1)
            err.seek(0);error=err.read(CAPTURE_BYTES+1)
        outputs={};failure=None
        if rc!=0:failure="nonzero_process_exit"
        elif specs:
            try:raw,outputs=decode_outputs(raw,specs)
            except (ValueError,TypeError,UnicodeError,RecursionError):failure="invalid_named_outputs"
        if FRAME in raw:raw=raw.split(FRAME,1)[0]
        stdout_cut=len(raw)>4000;stderr_cut=len(error)>2000
        if stdout_cut or stderr_cut:failure=failure or "truncated_text"
        if failure:outputs={}
        return {"exit_code":rc,"stdout":raw[:4000].decode("utf-8","replace"),
                "stderr":error[:2000].decode("utf-8","replace"),"stdout_truncated":stdout_cut,
                "stderr_truncated":stderr_cut,"call_elapsed_s":round(time.monotonic()-start,3),
                "error":failure,"outputs":outputs}

class Ledger:
    def __init__(self,home,db,create=False,read_only=False):
        self.home=Path(home).resolve() if home is not None else None;self.path=Path(db).absolute()
        self.read_only=read_only
        if create and read_only:raise ValueError("cannot create read-only ledger")
        if not read_only:
            if home is None:raise ValueError("explicit verified runtime required")
            self.build,self.details=identity(home)
        if create:
            fd=os.open(self.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        info=self.path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode&0o077:
            raise ValueError("private regular ledger required")
        self.db=sqlite3.connect(self.path.as_uri()+("?mode=ro" if read_only else "?mode=rw"),uri=True,timeout=10)
        self.db.row_factory=sqlite3.Row
        if not read_only:self.db.execute("PRAGMA synchronous=FULL")
        try:
            if create:
                self.db.executescript("""
                CREATE TABLE identity(id INTEGER PRIMARY KEY CHECK(id=1),origin TEXT NOT NULL,build TEXT NOT NULL);
                CREATE TABLE jobs(job_id TEXT PRIMARY KEY,request_id TEXT UNIQUE NOT NULL,fingerprint TEXT NOT NULL,
                  manifest TEXT NOT NULL,state TEXT NOT NULL,attempt_id TEXT NOT NULL,
                  result TEXT,result_sha TEXT,CHECK(state IN ('running','succeeded','failed')));
                CREATE UNIQUE INDEX one_running ON jobs(state) WHERE state='running';
                CREATE TABLE blobs(sha TEXT PRIMARY KEY,data BLOB NOT NULL);
                """)
                with self.tx():self.db.execute("INSERT INTO identity VALUES(1,?,?)",("local-linux:"+uuid.uuid4().hex,self.build))
            r=self.db.execute("SELECT origin,build FROM identity WHERE id=1").fetchone()
            if r is None or not match(HASH,r["build"]) or not re.fullmatch(r"local-linux:[0-9a-f]{32}",r["origin"]):raise ValueError("invalid local identity")
            if read_only:self.build=r["build"]
            elif r["build"]!=self.build:raise ValueError("runtime build changed")
            self.origin=r["origin"]
        except BaseException:self.db.close();raise
    def close(self):self.db.close()
    @contextmanager
    def tx(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:yield;self.db.commit()
        except BaseException:self.db.rollback();raise
    def result(self,job_id):
        if not match(JOB,job_id):raise ValueError("invalid job ID")
        r=self.db.execute("SELECT * FROM jobs WHERE job_id=?",(job_id,)).fetchone()
        if r is None:raise ValueError("unknown job")
        manifest=json.loads(r["manifest"])
        if digest(canonical(manifest).encode())!=r["fingerprint"] or (manifest.get("origin"),manifest.get("runtime_build"),manifest.get("profile"),manifest.get("request_id"))!=(self.origin,self.build,PROFILE,r["request_id"]):raise ValueError("manifest integrity")
        o={"profile":PROFILE,"origin":self.origin,"runtime_build":self.build,"job_id":r["job_id"],
           "request_id":r["request_id"],"attempt_id":r["attempt_id"],"request_fingerprint":r["fingerprint"],
           "state":r["state"],"manifest":manifest,"stop_observed":r["state"]!="running","automatic_replay":False}
        if r["state"] not in ("running","succeeded","failed") or (r["result"] is None)!=(r["state"]=="running"):
            raise ValueError("terminal state integrity")
        if r["result"] is not None:
            if digest(r["result"].encode())!=r["result_sha"]:raise ValueError("result integrity")
            o["result"]=json.loads(r["result"]);o["result_sha256"]=r["result_sha"]
        return o
    def run(self,req,base):
        if self.read_only:raise ValueError("read-only ledger")
        if not isinstance(req,dict) or (req.get("execution_profile"),req.get("origin"),req.get("runtime_build"))!=(PROFILE,self.origin,self.build):raise ValueError("request runtime or origin mismatch")
        code,data,specs,files=validate(req,base)
        m={"schema":"lx.linux_cpu_job/v1","profile":PROFILE,"origin":self.origin,"runtime_build":self.build,
           "request_id":req["request_id"],"source_sha256":req["source_sha256"],"inputs":files,"outputs":specs}
        fp=digest(canonical(m).encode())
        with self.tx():
            old=self.db.execute("SELECT job_id,fingerprint FROM jobs WHERE request_id=?",(req["request_id"],)).fetchone()
            if old:
                if old["fingerprint"]!=fp:raise ValueError("idempotency conflict")
                return self.result(old["job_id"])
            if self.db.execute("SELECT 1 FROM jobs WHERE state='running'").fetchone():raise ValueError("slot held")
            if self.db.execute("SELECT count(*) FROM jobs").fetchone()[0]>=RETAINED_MAX:raise ValueError("retention full")
            job,attempt=uuid.uuid4().hex,uuid.uuid4().hex
            self.db.execute("INSERT INTO jobs VALUES(?,?,?,?,?,?,NULL,NULL)",
                            (job,req["request_id"],fp,canonical(m),"running",attempt))
        # A fresh synchronous launch follows the durable claim. Any host error
        # leaves the row held, rather than trying a second process or route.
        try:r=execute(self.home,code,data,specs)
        except Exception:
            return {**self.result(job),"code":"host_outcome_unknown","slot_held":True}
        outputs=r.pop("outputs")
        try:
            with self.tx():
                if not r["error"]:
                    rows=[]
                    for s in specs:
                        raw=outputs[s["name"]];h=digest(raw)
                        self.db.execute("INSERT OR IGNORE INTO blobs VALUES(?,?)",(h,raw))
                        b=self.db.execute("SELECT data FROM blobs WHERE sha=?",(h,)).fetchone()
                        if bytes(b[0])!=raw:raise ValueError("blob integrity")
                        rows.append({"name":s["name"],"bytes":len(raw),"sha256":h})
                    r["binary_outputs"]=rows
                body=canonical(r)
                state="failed" if r["error"] else "succeeded"
                if self.db.execute("UPDATE jobs SET state=?,result=?,result_sha=? WHERE job_id=? AND attempt_id=? AND state='running'",
                                   (state,body,digest(body.encode()),job,attempt)).rowcount!=1:
                    raise ValueError("attempt mismatch")
        except (sqlite3.Error,ValueError,KeyError):
            return {**self.result(job),"code":"terminal_commit_failed","slot_held":True}
        return self.result(job)
    def export(self,job_id,name,dest):
        r=self.result(job_id)
        if r["state"]!="succeeded":raise ValueError("output unavailable")
        items=[m for m in r["result"]["binary_outputs"] if m["name"]==name]
        if len(items)!=1:raise ValueError("unknown named output")
        m=items[0];b=self.db.execute("SELECT data FROM blobs WHERE sha=?",(m["sha256"],)).fetchone()
        if b is None:raise ValueError("missing output")
        data=bytes(b[0])
        if len(data)!=m["bytes"] or digest(data)!=m["sha256"]:raise ValueError("output integrity")
        dest=Path(dest).absolute();fd,tmp=tempfile.mkstemp(prefix=".lx-cpu-",dir=dest.parent)
        try:
            with os.fdopen(fd,"wb") as f:f.write(data);f.flush();os.fsync(f.fileno())
            os.link(tmp,dest)
            d=os.open(dest.parent,os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(d)
            finally:os.close(d)
        finally:os.unlink(tmp)
        return {"job_id":job_id,"name":name,"bytes":len(data),"sha256":m["sha256"],"execution_started":False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--home",type=Path);p.add_argument("--db",type=Path,required=True)
    sub=p.add_subparsers(dest="command",required=True);sub.add_parser("init")
    a=sub.add_parser("run");a.add_argument("request",type=Path);a.add_argument("--reviewed-local-source",action="store_true",required=True)
    a=sub.add_parser("result");a.add_argument("job_id")
    a=sub.add_parser("export");a.add_argument("job_id");a.add_argument("name");a.add_argument("destination",type=Path)
    a=p.parse_args();j=Ledger(a.home,a.db,create=a.command=="init",read_only=a.command in ("result","export"))
    try:
        if a.command=="init":out={"origin":j.origin,"runtime_build":j.build,"profile":PROFILE,"capabilities":j.details}
        elif a.command=="run":
            from portable_plan import load_json
            out=j.run(load_json(a.request),a.request.resolve().parent)
        elif a.command=="result":out=j.result(a.job_id)
        else:out=j.export(a.job_id,a.name,a.destination)
        print(json.dumps(out,indent=2,ensure_ascii=False))
        return 0 if out.get("state") in (None,"succeeded") else 1 if out.get("state")=="failed" else 3
    finally:j.close()
if __name__=="__main__":raise SystemExit(main())
