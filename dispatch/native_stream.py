"""Bounded, resumable fixed-record and checkpoint-only local native streams.

No network, implicit retries, new runtime permissions, or host execution of
guest source. One explicit step per chunk, using the existing native ledger.
"""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import tempfile

from native_jobs import Jobs, digest, SCHEMA_VERSION
from native_engine import PROFILE, build_id
from native_cli import export_output
from native_workflow_step import run_workflow
from workflow_journal import Journal
from workflow_plan import HASH, IDENT, INPUT_NAME, NATIVE_FUEL, LOCAL_ORIGIN, canonical, sha, validate, plan, binary_metadata
from portable_plan import load_json

CONFIG="lx.native_stream/v1"
PLAN="lx.native_stream_plan/v1"
MAX_STAGES=128
RANGE=256*1024
COMMON={"workflow_id","total_records","records_per_chunk","step_code","state_max_bytes","extra_outputs","dependencies","scratch_bytes","fuel"}
CONFIG_FIELDS=COMMON|{"schema","sources","initial_state"}
PLAN_FIELDS=COMMON|{"schema","sources","initial_state","origin","runtime_build","plan_sha256"}

def exact(x,fields,label):
    if not isinstance(x,dict) or set(x)!=fields:raise ValueError("invalid "+label+" fields")
def uint(x,lo,hi):return type(x) is int and lo<=x<=hi
def match(rx,x):return isinstance(x,str) and rx.fullmatch(x) is not None
def valid_text(x,limit):
    return isinstance(x,str) and bool(x.strip()) and "\0" not in x and len(x.encode("utf-8"))<=limit

def chunks(total,count):
    return [(start,min(count,total-start)) for start in range(0,total,count)]

def check_common(x):
    if not match(IDENT,x["workflow_id"]) or not valid_text(x["step_code"],16384):
        raise ValueError("invalid stream identity or source")
    if not uint(x["total_records"],1,10**9) or not uint(x["records_per_chunk"],1,10**9):
        raise ValueError("invalid record counts")
    n=(x["total_records"]+x["records_per_chunk"]-1)//x["records_per_chunk"]
    if n>MAX_STAGES:raise ValueError("stream exceeds 128 stages")
    if not uint(x["state_max_bytes"],1,RANGE) or not uint(x["fuel"],1,NATIVE_FUEL) or not uint(x["scratch_bytes"],0,8*1024*1024):
        raise ValueError("invalid resource limit")
    if not isinstance(x["extra_outputs"],list) or len(x["extra_outputs"])>3:
        raise ValueError("invalid extra outputs")
    names={"state"}
    for f in x["extra_outputs"]:
        exact(f,{"name","max_bytes"},"extra output")
        if not match(INPUT_NAME,f["name"]) or f["name"] in names or not uint(f["max_bytes"],1,RANGE):
            raise ValueError("invalid extra output")
        names.add(f["name"])
    deps=x["dependencies"]
    if not isinstance(deps,list) or len(deps)>4:raise ValueError("invalid native dependencies")
    seen=set()
    for d in deps:
        exact(d,{"format","dataset_id","sha256"},"dependency")
        if not match(HASH,d["dataset_id"]) or d["dataset_id"]!=d["sha256"] or d["format"] not in ("zip","directory") or d["dataset_id"] in seen:
            raise ValueError("invalid native dependency")
        seen.add(d["dataset_id"])
    if not isinstance(x["sources"],list) or len(x["sources"])>3:
        raise ValueError("at most three aligned data sources")
    names={"state"}
    for f in x["sources"]:
        if not isinstance(f,dict) or not match(INPUT_NAME,f.get("name")) or f["name"] in names or not uint(f.get("record_bytes"),1,RANGE) or not match(HASH,f.get("sha256")):
            raise ValueError("invalid or duplicate source")
        if min(x["total_records"],x["records_per_chunk"])*f["record_bytes"]>RANGE:
            raise ValueError("source chunk exceeds 256 KiB")
        names.add(f["name"])
    return chunks(x["total_records"],x["records_per_chunk"])

def validate_config(x):
    exact(x,CONFIG_FIELDS,"stream config")
    if x["schema"]!=CONFIG:raise ValueError("invalid stream schema")
    ranges=check_common(x)
    for f in x["sources"]:
        exact(f,{"name","path","record_bytes","sha256"},"file source")
        if not valid_text(f["path"],4096):raise ValueError("invalid source path")
    s=x["initial_state"]
    exact(s,{"path","sha256"},"initial checkpoint")
    if not valid_text(s["path"],4096) or not match(HASH,s["sha256"]):
        raise ValueError("invalid initial checkpoint")
    return ranges

def binding(name,part):
    return {"name":name,"dataset_id":part["dataset_id"],"offset":0,"length":part["bytes"],"sha256":part["dataset_id"]}

def body_hash(x):return sha(canonical({k:v for k,v in x.items() if k!="plan_sha256"}))

def compile_plan(x):
    exact(x,PLAN_FIELDS,"stream plan")
    if x["schema"]!=PLAN or not match(LOCAL_ORIGIN,x["origin"]) or not match(HASH,x["runtime_build"]) or x["plan_sha256"]!=body_hash(x):
        raise ValueError("invalid stream plan identity")
    ranges=check_common(x)
    initial=x["initial_state"]
    exact(initial,{"dataset_id","bytes"},"initial checkpoint")
    if not match(HASH,initial["dataset_id"]) or not uint(initial["bytes"],1,x["state_max_bytes"]):
        raise ValueError("invalid initial checkpoint")
    for f in x["sources"]:
        exact(f,{"name","record_bytes","sha256","bytes","chunks"},"source manifest")
        if type(f["bytes"]) is not int or f["bytes"]!=x["total_records"]*f["record_bytes"] or not isinstance(f["chunks"],list) or len(f["chunks"])!=len(ranges):
            raise ValueError("source coverage mismatch")
        for part,(_,count) in zip(f["chunks"],ranges):
            exact(part,{"dataset_id","bytes"},"chunk")
            if not match(HASH,part["dataset_id"]) or type(part["bytes"]) is not int or part["bytes"]!=count*f["record_bytes"]:
                raise ValueError("chunk length or digest mismatch")
    steps=[]
    for i,(start,count) in enumerate(ranges):
        previous=f"chunk-{i-1:03d}" if i else None
        # The source is compiled inside the guest. Per-stage constants are
        # trusted integers, not string interpolation of guest code.
        prefix=(f"LX_CHUNK_INDEX={i}\nLX_RECORD_START={start}\nLX_RECORD_COUNT={count}\n"
                f"LX_TOTAL_RECORDS={x['total_records']}\nLX_IS_LAST={i==len(ranges)-1!r}\n")
        code=prefix+"exec(compile("+repr(x["step_code"])+", '<lx-stream-step>', 'exec'), globals())\n"
        inputs=[{"name":"state","from_step":previous,"output":"state"}] if previous else [binding("state",initial)]
        inputs += [binding(f["name"],f["chunks"][i]) for f in x["sources"]]
        stage={"id":f"chunk-{i:03d}","code":code,"needs":[previous] if previous else [],
               "datasets":inputs,"outputs":[{"name":"state","max_bytes":x["state_max_bytes"]},*x["extra_outputs"]],
               "fuel":x["fuel"],"scratch_bytes":x["scratch_bytes"]}
        if x["dependencies"]:stage["dependencies"]=x["dependencies"]
        steps.append(stage)
    spec={"workflow_id":"stream-"+x["plan_sha256"][:32],"origin":x["origin"],"runtime_build":x["runtime_build"],
          "execution_profile":PROFILE,"steps":steps}
    validate(spec)
    return spec

def regular_file(path):
    fd=os.open(path,os.O_RDONLY|getattr(os,"O_NONBLOCK",0)|getattr(os,"O_CLOEXEC",0))
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):raise ValueError("stream inputs must be regular files")
        return os.fdopen(fd,"rb")
    except BaseException:os.close(fd);raise

def require_db(jobs,x=None):
    if jobs.schema_version!=SCHEMA_VERSION or jobs.build!=jobs.pinned_build or jobs.build!=build_id():
        raise ValueError("stream requires current native build and schema")
    if x is not None and (x["origin"],x["runtime_build"])!=(jobs.origin,jobs.pinned_build):
        raise ValueError("stream database identity mismatch")

def prepare(jobs,config,base_dir):
    """Snapshot all local input bytes into the existing store in one transaction.

    No job is submitted. Full-file hashes verify the exact sequence, and each
    bounded chunk has its own immutable ID. Failed preparation rolls back all
    new blobs and pins. Existing caller data is not deleted or modified.
    """
    ranges=validate_config(config);require_db(jobs)
    body={k:config[k] for k in COMMON}
    body.update(schema=PLAN,origin=jobs.origin,runtime_build=jobs.pinned_build,sources=[])
    base=Path(base_dir)
    def store(raw):
        id_=jobs._store(raw)
        jobs.db.execute("INSERT OR IGNORE INTO blob_pins VALUES(?)",(id_,))
        return {"dataset_id":id_,"bytes":len(raw)}
    with jobs.tx():
        require_db(jobs)
        with regular_file(base/config["initial_state"]["path"]) as f:
            raw=f.read(config["state_max_bytes"]+1)
        if not 1<=len(raw)<=config["state_max_bytes"] or digest(raw)!=config["initial_state"]["sha256"]:
            raise ValueError("initial checkpoint size or SHA-256 mismatch")
        body["initial_state"]=store(raw)
        for s in config["sources"]:
            h=hashlib.sha256();parts=[]
            with regular_file(base/s["path"]) as f:
                expected_bytes=config["total_records"]*s["record_bytes"]
                if os.fstat(f.fileno()).st_size!=expected_bytes:
                    raise ValueError("source size is not the declared fixed-record length")
                for _,count in ranges:
                    n=count*s["record_bytes"]
                    raw=f.read(n)
                    if len(raw)!=n:raise ValueError("source ended before declared record count")
                    h.update(raw);parts.append(store(raw))
                if f.read(1):raise ValueError("source contains extra bytes")
            if h.hexdigest()!=s["sha256"]:raise ValueError("source SHA-256 mismatch")
            body["sources"].append({"name":s["name"],"record_bytes":s["record_bytes"],"sha256":s["sha256"],
                                    "bytes":expected_bytes,"chunks":parts})
        # Existing backend validates aggregate bundle limits before publication.
        if body["dependencies"]:
            from native_bundles import prepare_bundles
            prepare_bundles(body["dependencies"],None,jobs._blob)
            for d in body["dependencies"]:
                jobs.db.execute("INSERT OR IGNORE INTO blob_pins VALUES(?)",(d["dataset_id"],))
        result={**body,"plan_sha256":body_hash(body)}
        compile_plan(result)
    return result

def verify_inputs(jobs,x):
    """Read-only audit of all registered chunk bytes and their source digests."""
    compile_plan(x);require_db(jobs,x)
    with jobs.tx():
        raw=jobs._blob(x["initial_state"]["dataset_id"])
        if len(raw)!=x["initial_state"]["bytes"]:raise ValueError("initial checkpoint mismatch")
        for s in x["sources"]:
            h=hashlib.sha256();n=0
            for part in s["chunks"]:
                raw=jobs._blob(part["dataset_id"])
                if len(raw)!=part["bytes"]:raise ValueError("chunk length mismatch")
                h.update(raw);n+=len(raw)
            if n!=s["bytes"] or h.hexdigest()!=s["sha256"]:raise ValueError("source snapshot mismatch")
        if x["dependencies"]:
            from native_bundles import prepare_bundles
            prepare_bundles(x["dependencies"],None,jobs._blob)
    return {"state":"verified","plan_sha256":x["plan_sha256"],"input_bytes":sum(s["bytes"] for s in x["sources"]),
            "chunk_count":len(compile_plan(x)["steps"]),"execution_started":False}

def publish_plan(x,path):
    path=Path(path).absolute()
    if os.path.lexists(path):raise FileExistsError(path)
    fd,tmp=tempfile.mkstemp(prefix=".lx-stream-",dir=path.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            f.write(json.dumps(x,indent=2,ensure_ascii=False,sort_keys=True)+"\n")
            f.flush();os.fsync(f.fileno())
        os.link(tmp,path)
        dirfd=os.open(path.parent,os.O_RDONLY|getattr(os,"O_DIRECTORY",0))
        try:os.fsync(dirfd)
        finally:os.close(dirfd)
    finally:os.unlink(tmp)

def open_journal(path,x,create=False):
    spec=compile_plan(x);p=Path(path).absolute();new=False
    if create:
        try:fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        except FileExistsError:pass
        else:os.close(fd);new=True
    if not new:
        info=p.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode&0o077:
            raise ValueError("stream journal must be a private regular file")
        with closing(sqlite3.connect(p.as_uri()+"?mode=ro",uri=True)) as db:
            try:row=db.execute("SELECT plan_sha FROM stream_identity WHERE id=1").fetchone()
            except sqlite3.Error as e:raise ValueError("unrelated or uninitialized stream journal") from e
            if row!=(x["plan_sha256"],):raise ValueError("stream journal is pinned")
    j=Journal(p,spec)
    try:
        with j.tx():
            j.db.execute("CREATE TABLE IF NOT EXISTS stream_identity(id INTEGER PRIMARY KEY CHECK(id=1),plan_sha TEXT NOT NULL)")
            j.db.execute("INSERT OR IGNORE INTO stream_identity VALUES(1,?)",(x["plan_sha256"],))
            if j.db.execute("SELECT plan_sha FROM stream_identity WHERE id=1").fetchone()!=(x["plan_sha256"],):
                raise ValueError("stream journal is pinned")
    except BaseException:j.close();raise
    return j

def status(j,x):
    if j.spec!=compile_plan(x):raise ValueError("journal does not match stream")
    ranges=chunks(x["total_records"],x["records_per_chunk"])
    with j.tx():
        records=j._records();view=plan(j.spec,records)
        n=0;last=None
        for i,row in enumerate(view["stages"]):
            if row["state"]!="completed":break
            result=records[row["id"]]["result"];m=binary_metadata(result,"state")
            n+=1
            last={"chunk_index":i,"job_id":result["job_id"],"attempt_id":result["attempt_id"],"state":m}
        processed=sum(count for _,count in ranges[:n])
        states={r["state"] for r in view["stages"]}
        unresolved=any(r["state"]=="unresolved" and (records.get(r["id"],{}).get("receipt") or {}).get("state")!="queued" for r in view["stages"])
        state="completed" if n==len(ranges) else "failed" if states&{"failed","incomplete"} else "held" if "mismatched" in states or unresolved else "paused"
        return {"state":state,"plan_sha256":x["plan_sha256"],"completed_chunks":n,"total_chunks":len(ranges),
                "completed_records":processed,"total_records":x["total_records"],"latest_checkpoint":last,
                "execution_started":False,"stages":[{"id":r["id"],"state":r["state"]} for r in view["stages"]]}

def run(jobs,j,x,max_actions):
    require_db(jobs,x)
    if j.spec!=compile_plan(x):raise ValueError("journal does not match stream")
    # Native admission re-verifies selected bytes and each dependency at each
    # chunk. Never use a lost/purged receipt as permission to replay.
    verify_inputs(jobs,x)
    result=run_workflow(jobs,j,max_actions)
    return {"workflow":result,"stream":status(j,x)}

def export_checkpoint(jobs,j,x,destination,name="state"):
    require_db(jobs,x)
    s=status(j,x);last=s["latest_checkpoint"]
    if last is None:raise ValueError("no completed checkpoint")
    with j.tx():
        record=j._records()[f"chunk-{last['chunk_index']:03d}"]
        result=jobs.result(last["job_id"])
        if result!=record["result"]:raise ValueError("checkpoint result changed or was purged")
    return {**export_output(jobs,last["job_id"],destination,name),"completed_records":s["completed_records"],
            "plan_sha256":x["plan_sha256"]}

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="command",required=True)
    a=sub.add_parser("prepare");a.add_argument("config",type=Path);a.add_argument("jobs_db",type=Path);a.add_argument("output",type=Path)
    a=sub.add_parser("verify");a.add_argument("plan",type=Path);a.add_argument("jobs_db",type=Path)
    for action in ("run","status","export"):
        a=sub.add_parser(action);a.add_argument("plan",type=Path);a.add_argument("jobs_db",type=Path);a.add_argument("journal",type=Path)
        if action=="run":a.add_argument("--max-actions",type=int,default=8)
        if action=="export":
            a.add_argument("destination",type=Path);a.add_argument("--name",default="state")
    a=p.parse_args();jobs=Jobs(a.jobs_db)
    try:
        if a.command=="prepare":
            if os.path.lexists(a.output):raise FileExistsError(a.output)
            if not a.output.absolute().parent.is_dir():raise ValueError("plan output parent must exist")
            out=prepare(jobs,load_json(a.config),a.config.resolve().parent);publish_plan(out,a.output)
        else:
            x=load_json(a.plan);compile_plan(x);require_db(jobs,x)
            if a.command=="verify":out=verify_inputs(jobs,x)
            else:
                if a.jobs_db.resolve()==a.journal.resolve():raise ValueError("job store and stream journal must differ")
                j=open_journal(a.journal,x,create=a.command=="run")
                try:
                    if a.command=="run":out=run(jobs,j,x,a.max_actions)
                    elif a.command=="status":out=status(j,x)
                    else:out=export_checkpoint(jobs,j,x,a.destination,a.name)
                finally:j.close()
        print(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True))
        state=out.get("workflow",{}).get("state",out.get("state"))
        return 1 if state=="failed" else 3 if state in ("held","paused") else 0
    finally:jobs.close()

if __name__=="__main__":raise SystemExit(main())
