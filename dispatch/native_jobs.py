"""Durable local-only LX native jobs and content-addressed results.

One database, one running guest, explicit continue. Never launches a
process shell, contacts Sites, retries a running job or opens a network server.
"""
import argparse
import base64
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import time
import uuid
from native_engine import (PROFILE,FUEL_MAX,MEMORY_MAX,DEADLINE,STDOUT_MAX,
                           STDERR_MAX,INPUT_MAX,OUTPUT_MAX,MAX_ITEMS,Engine,build_id)

HASH=re.compile(r"[0-9a-f]{64}")
ID=re.compile(r"[0-9a-f]{32}")
REQUEST=re.compile(r"[A-Za-z0-9_-]{1,80}")
NAME=re.compile(r"[a-z0-9][a-z0-9_-]{0,31}")
STORE_MAX=128*1024*1024
DATASET_MAX=16*1024*1024
JOBS_MAX=512
QUEUE_MAX=32

def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
def digest(data):return hashlib.sha256(data).hexdigest()
def matches(rx,x):return isinstance(x,str) and rx.fullmatch(x) is not None
def integer(x,a,b):return type(x) is int and a<=x<=b
def now():return int(time.time()*1000)

class Rejected(ValueError):
    def __init__(self,code):self.code=code;super().__init__(code)

class Jobs:
    def __init__(self,path,engine=None,*,create=False):
        self.path=Path(path).resolve()
        self.engine=engine
        self.build=engine.build if engine is not None else build_id()
        if create:
            fd=os.open(self.path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
        # An ordinary read/open never silently creates a new execution identity.
        self.db=sqlite3.connect(self.path.as_uri()+"?mode=rw",uri=True,timeout=10)
        self.db.row_factory=sqlite3.Row
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("PRAGMA foreign_keys=ON")
        try:
            if create:
                self.db.executescript("""
                CREATE TABLE identity (id INTEGER PRIMARY KEY CHECK(id=1), origin TEXT NOT NULL, build TEXT NOT NULL);
                CREATE TABLE blobs (sha TEXT PRIMARY KEY, bytes INTEGER NOT NULL, data BLOB NOT NULL CHECK(length(data)=bytes));
                CREATE TABLE jobs (
                    seq INTEGER PRIMARY KEY, job_id TEXT NOT NULL UNIQUE,
                    request_id TEXT NOT NULL UNIQUE, fingerprint TEXT NOT NULL,
                    payload TEXT NOT NULL, manifest TEXT NOT NULL,
                    state TEXT NOT NULL, attempt_id TEXT, submitted_at INTEGER NOT NULL,
                    started_at INTEGER, finished_at INTEGER, result TEXT, result_sha TEXT,
                    CHECK(state IN ('queued','running','succeeded','failed'))
                );
                CREATE UNIQUE INDEX one_running ON jobs(state) WHERE state='running';
                """)
                with self.tx():
                    self.db.execute("INSERT INTO identity VALUES(1,?,?)",("local:"+uuid.uuid4().hex,self.build))
            row=self.db.execute("SELECT origin,build FROM identity WHERE id=1").fetchone()
            if row is None:raise ValueError("uninitialized native job database")
            self.origin=row["origin"]
            self.pinned_build=row["build"]
        except BaseException:
            self.db.close();raise
    def close(self):self.db.close()
    @contextmanager
    def tx(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback();raise
    def capabilities(self):
        if self.engine is None:self.engine=Engine()
        if self.engine.build!=self.pinned_build or self.engine.build!=self.build:
            raise Rejected("runtime_build_mismatch")
        return {**self.engine.capabilities(),"origin":self.origin,"active_slots":1,"queue_max":QUEUE_MAX,
                "jobs_max":JOBS_MAX,"store_bytes_max":STORE_MAX,"dataset_bytes_max":DATASET_MAX,
                "result_retention":"archived","automatic_replay":False,"scope":"local_database_only"}
    def _blob(self,sha):
        if not matches(HASH,sha):raise Rejected("invalid_dataset_id")
        row=self.db.execute("SELECT bytes,data FROM blobs WHERE sha=?",(sha,)).fetchone()
        if row is None:raise Rejected("dataset_not_found")
        raw=bytes(row["data"])
        if not 1<=row["bytes"]<=DATASET_MAX or len(raw)!=row["bytes"] or digest(raw)!=sha:
            raise Rejected("dataset_integrity")
        return raw
    def _store(self,data):
        if not isinstance(data,bytes) or not 1<=len(data)<=DATASET_MAX:
            raise Rejected("invalid_dataset_size")
        sha=digest(data)
        if self.db.execute("SELECT 1 FROM blobs WHERE sha=?",(sha,)).fetchone():
            if self._blob(sha)!=data:raise Rejected("dataset_integrity")
            return sha
        used=self.db.execute("SELECT coalesce(sum(bytes),0) FROM blobs").fetchone()[0]
        if used+len(data)>STORE_MAX:raise Rejected("storage_capacity")
        self.db.execute("INSERT INTO blobs VALUES(?,?,?)",(sha,len(data),data))
        return sha
    def put(self,data):
        with self.tx():sha=self._store(data)
        return {"dataset_id":sha,"sha256":sha,"bytes":len(data),"origin":self.origin}
    def _identity(self,a):
        if a.get("execution_profile")!=PROFILE or a.get("origin")!=self.origin or a.get("runtime_build")!=self.pinned_build or self.build!=self.pinned_build:
            raise Rejected("runtime_or_origin_mismatch")
    def _validate(self,a):
        if not isinstance(a,dict) or set(a)-{"execution_profile","origin","runtime_build","request_id","code","inputs","dataset_id","offset","length"}:
            raise Rejected("invalid_request")
        self._identity(a)
        code=a.get("code");rid=a.get("request_id")
        if not matches(REQUEST,rid) or not isinstance(code,str) or not code.strip() or "\0" in code or len(code.encode("utf-8"))>16384:
            raise Rejected("invalid_request")
        opts=a.get("inputs",{})
        if not isinstance(opts,dict) or set(opts)-{"retain_result","fuel","datasets","outputs","artifact","artifact_limit"}:
            raise Rejected("unsupported_native_inputs")
        if opts.get("retain_result",True) is not True:raise Rejected("native_results_are_archived")
        fuel=opts.get("fuel",FUEL_MAX)
        if not integer(fuel,1,FUEL_MAX):raise Rejected("invalid_fuel")
        specs=opts.get("outputs",[])
        if "outputs" in opts and (not isinstance(specs,list) or not 1<=len(specs)<=MAX_ITEMS or "artifact" in opts or "artifact_limit" in opts):
            raise Rejected("invalid_outputs")
        if not isinstance(specs,list):raise Rejected("invalid_outputs")
        names=set()
        for s in specs:
            if not isinstance(s,dict) or set(s)!={"name","max_bytes"} or not matches(NAME,s["name"]) or s["name"] in names or not integer(s["max_bytes"],1,OUTPUT_MAX):
                raise Rejected("invalid_outputs")
            names.add(s["name"])
        if "artifact" in opts:
            if opts["artifact"]!="binary" or not integer(opts.get("artifact_limit",65536),1,OUTPUT_MAX):
                raise Rejected("unsupported_artifact")
            specs=[{"name":"artifact","max_bytes":opts.get("artifact_limit",65536)}]
        elif "artifact_limit" in opts:raise Rejected("invalid_outputs")
        files=opts.get("datasets",[])
        legacy={k for k in ("dataset_id","offset","length") if k in a}
        if legacy and (legacy!={"dataset_id","offset","length"} or "datasets" in opts):
            raise Rejected("invalid_named_inputs")
        if "datasets" in opts and (not isinstance(files,list) or not 1<=len(files)<=MAX_ITEMS):
            raise Rejected("invalid_named_inputs")
        if not isinstance(files,list):raise Rejected("invalid_named_inputs")
        names=set()
        for f in files:
            if not isinstance(f,dict) or set(f)!={"name","dataset_id","offset","length","sha256"} or not matches(NAME,f["name"]) or f["name"] in names or not matches(HASH,f["dataset_id"]) or not matches(HASH,f["sha256"]) or not integer(f["offset"],0,DATASET_MAX) or not integer(f["length"],1,INPUT_MAX):
                raise Rejected("invalid_named_inputs")
            names.add(f["name"])
        if legacy and (not matches(HASH,a["dataset_id"]) or not integer(a["offset"],0,DATASET_MAX) or not integer(a["length"],1,INPUT_MAX)):
            raise Rejected("invalid_dataset_range")
        return specs,fuel
    def _inputs(self,a):
        result={}
        def selected(f):
            raw=self._blob(f["dataset_id"])
            offset,length=f["offset"],f["length"]
            if offset>len(raw)-length:raise Rejected("invalid_dataset_range")
            part=raw[offset:offset+length]
            if "sha256" in f and digest(part)!=f["sha256"]:raise Rejected("dataset_range_mismatch")
            return part
        for f in a.get("inputs",{}).get("datasets",[]):
            result["/input-"+f["name"]+".bin"]=selected(f)
        if "dataset_id" in a:result["/dataset.bin"]=selected(a)
        return result
    def _manifest(self,a,fingerprint,specs,fuel):
        opts=a.get("inputs",{})
        m={"schema":"lx.native.execution/v1","execution_profile":PROFILE,"runtime":"local-wasmtime",
           "origin":self.origin,"runtime_build":self.pinned_build,"request_fingerprint":fingerprint,
           "source_sha256":digest(a["code"].encode("utf-8")),"source_bytes":len(a["code"].encode("utf-8")),
           "result_retention":"archived","python_version":"3.15.2","abi":"wasm32-wasip1-reactor",
           "fuel_metric":"wasmtime_instruction_fuel","limits":{"fuel":fuel,"guest_linear_memory_bytes":MEMORY_MAX,
             "guest_deadline_s":DEADLINE,"stdout_bytes":STDOUT_MAX,"stderr_bytes":STDERR_MAX}}
        if "datasets" in opts:m["datasets"]=[{"name":f["name"],"dataset_id":f["dataset_id"],"offset_bytes":f["offset"],"length_bytes":f["length"],"sha256":f["sha256"]} for f in opts["datasets"]]
        if "dataset_id" in a:m["dataset"]={"dataset_id":a["dataset_id"],"offset_bytes":a["offset"],"length_bytes":a["length"]}
        if opts.get("artifact")=="binary":m["artifact"]={"mime_type":"application/octet-stream","max_bytes":specs[0]["max_bytes"]}
        elif specs:m["outputs"]=[{"name":s["name"],"mime_type":"application/octet-stream","max_bytes":s["max_bytes"]} for s in specs]
        return m
    def _row(self,job_id):
        if not matches(ID,job_id):raise Rejected("invalid_job_id")
        r=self.db.execute("SELECT * FROM jobs WHERE job_id=?",(job_id,)).fetchone()
        if r is None:raise Rejected("unknown_job")
        return r
    def _info(self,r,include_result=False):
        m=json.loads(r["manifest"])
        if m.get("request_fingerprint")!=r["fingerprint"] or m.get("runtime_build")!=self.pinned_build or m.get("origin")!=self.origin:
            raise Rejected("manifest_integrity")
        result={"origin":self.origin,"execution_profile":PROFILE,"job_id":r["job_id"],"state":r["state"],
                "submitted_at":r["submitted_at"],"execution_manifest":m,
                "stop_observed":r["state"] in ("succeeded","failed"),"automatically_replayed":False}
        for k in ("attempt_id","started_at","finished_at"):
            if r[k] is not None:result[k]=r[k]
        if r["state"]=="running":result["slot_held"]=True
        if include_result and r["result"] is not None:
            if digest(r["result"].encode("utf-8"))!=r["result_sha"]:raise Rejected("result_integrity")
            outcome=json.loads(r["result"])
            if outcome["state"]!=r["state"]:raise Rejected("result_integrity")
            result.update(outcome)
            result["result_sha256"]=r["result_sha"]
        return result
    def submit(self,a):
        specs,fuel=self._validate(a)
        payload=canonical(a);fingerprint=digest(payload.encode("utf-8"))
        with self.tx():
            prior=self.db.execute("SELECT * FROM jobs WHERE request_id=?",(a["request_id"],)).fetchone()
            if prior:
                if prior["fingerprint"]!=fingerprint:raise Rejected("idempotency_conflict")
                return self._info(prior)
            if self.db.execute("SELECT count(*) FROM jobs").fetchone()[0]>=JOBS_MAX:raise Rejected("request_history_full")
            if self.db.execute("SELECT count(*) FROM jobs WHERE state='queued'").fetchone()[0]>=QUEUE_MAX:raise Rejected("queue_full")
            self._inputs(a)  # verify current immutable bytes before accepting
            job_id=uuid.uuid4().hex
            manifest=canonical(self._manifest(a,fingerprint,specs,fuel))
            self.db.execute("INSERT INTO jobs(job_id,request_id,fingerprint,payload,manifest,state,submitted_at) VALUES(?,?,?,?,?,'queued',?)",
                            (job_id,a["request_id"],fingerprint,payload,manifest,now()))
            return self._info(self._row(job_id))
    def receipt(self,request_id,expected_fingerprint=None):
        if not matches(REQUEST,request_id) or expected_fingerprint is not None and not matches(HASH,expected_fingerprint):
            raise Rejected("invalid_request")
        r=self.db.execute("SELECT * FROM jobs WHERE request_id=?",(request_id,)).fetchone()
        if r is None:return {"code":"receipt_not_found","safe_to_retry":False}
        if expected_fingerprint is not None and r["fingerprint"]!=expected_fingerprint:raise Rejected("receipt_fingerprint_mismatch")
        info=self._info(r)
        return {"origin":self.origin,"execution_profile":PROFILE,"request_id":request_id,"request_fingerprint":r["fingerprint"],
                "job_id":r["job_id"],"state":r["state"],"stop_observed":info["stop_observed"],
                **({"attempt_id":r["attempt_id"]} if r["attempt_id"] else {}),"dispatch":"not_requested"}
    def result(self,job_id):return self._info(self._row(job_id),True)
    def continue_job(self,job_id):
        # Completed/running records remain readable without importing the engine.
        initial=self._row(job_id)
        if initial["state"]!="queued":return self._info(initial,True)
        # Load the trusted backend before claiming. Never invoke it during reads.
        if self.engine is None:self.engine=Engine()
        if self.engine.build!=self.pinned_build or self.build!=self.pinned_build:raise Rejected("runtime_build_mismatch")
        with self.tx():
            r=self._row(job_id)
            if r["state"]!="queued":return self._info(r,True)
            if self.db.execute("SELECT 1 FROM jobs WHERE state='running'").fetchone():
                raise Rejected("slot_held")
            first=self.db.execute("SELECT job_id FROM jobs WHERE state='queued' ORDER BY seq LIMIT 1").fetchone()
            if first["job_id"]!=job_id:raise Rejected("not_queue_head")
            a=json.loads(r["payload"])
            if digest(r["payload"].encode("utf-8"))!=r["fingerprint"]:raise Rejected("payload_integrity")
            specs,fuel=self._validate(a)
            if canonical(self._manifest(a,r["fingerprint"],specs,fuel))!=r["manifest"]:raise Rejected("manifest_integrity")
            inputs=self._inputs(a)
            attempt=uuid.uuid4().hex
            self.db.execute("UPDATE jobs SET state='running',attempt_id=?,started_at=? WHERE job_id=? AND state='queued'",(attempt,now(),job_id))
        # A committed claim exists before the call. Uncertain host errors and
        # terminal persistence failures deliberately leave the running row held.
        try:result,outputs,failure=self.engine.run(a["code"],inputs,specs,fuel)
        except Exception:
            return {**self.result(job_id),"code":"host_outcome_unknown","slot_held":True}
        # Trust the backend's returned stop, not guest-provided footer metadata.
        try:
            with self.tx():
                r=self._row(job_id)
                if r["state"]!="running" or r["attempt_id"]!=attempt:raise Rejected("attempt_mismatch")
                if not failure and (not isinstance(outputs,dict) or set(outputs)!={s["name"] for s in specs} or any(not isinstance(outputs[s["name"]],bytes) or not 1<=len(outputs[s["name"]])<=s["max_bytes"] for s in specs)):
                    failure="invalid_named_outputs"
                if not failure and result.get("exit_code")!=0:failure="nonzero_exit"
                # Save all outputs and terminal receipt in one transaction.
                if not failure:
                    items=[]
                    self.db.execute("SAVEPOINT outputs")
                    try:
                        for s in specs:
                            data=outputs[s["name"]];sha=self._store(data)
                            items.append({"name":s["name"],"dataset_id":sha,"sha256":sha,"bytes":len(data),"mime_type":"application/octet-stream"})
                    except Rejected:
                        self.db.execute("ROLLBACK TO outputs")
                        failure="artifact_storage_failed"
                    finally:self.db.execute("RELEASE outputs")
                    if not failure:
                        if a.get("inputs",{}).get("artifact")=="binary":
                            result["binary_artifact"]={k:v for k,v in items[0].items() if k!="name"}
                        elif items:result["binary_outputs"]=items
                state="failed" if failure else "succeeded"
                outcome={"state":state,"result":result,**({"error":failure} if failure else {})}
                body=canonical(outcome)
                self.db.execute("UPDATE jobs SET state=?,finished_at=?,result=?,result_sha=? WHERE job_id=? AND state='running' AND attempt_id=?",
                                (state,now(),body,digest(body.encode("utf-8")),job_id,attempt))
        except (sqlite3.Error,Rejected):
            # Rollback all artifacts/terminal changes. Do not rerun the guest.
            return {**self.result(job_id),"code":"terminal_commit_failed","slot_held":True}
        return self.result(job_id)
    def read_output(self,job_id,offset,length,name=None):
        if not integer(offset,0,OUTPUT_MAX) or not integer(length,1,8192) or name is not None and not matches(NAME,name):
            raise Rejected("invalid_artifact_range")
        r=self.result(job_id)
        if r["state"]!="succeeded":raise Rejected("artifact_unavailable")
        result=r["result"]
        m=result.get("binary_artifact") if name is None else next((x for x in result.get("binary_outputs",[]) if x["name"]==name),None)
        if not m:raise Rejected("artifact_unavailable")
        raw=self._blob(m["sha256"])
        if len(raw)!=m["bytes"] or m["dataset_id"]!=m["sha256"]:raise Rejected("artifact_integrity")
        if offset>len(raw)-length:raise Rejected("invalid_artifact_range")
        chunk=raw[offset:offset+length]
        return {**m,"origin":self.origin,"job_id":job_id,"attempt_id":r["attempt_id"],"offset":offset,"length":length,
                "chunk_sha256":digest(chunk),"base64":base64.b64encode(chunk).decode("ascii")}
    def call(self,tool,args):
        # Small local API, no network. Exact local tool names cannot be used
        # as a silent fallback for existing remote runner_* tools.
        routes={"native_capabilities":(set(),lambda:self.capabilities()),
                "native_submit":(None,lambda:self.submit(args)),
                "native_receipt":({"request_id","expected_fingerprint"},lambda:self.receipt(**args)),
                "native_result":({"job_id"},lambda:self.result(**args)),
                "native_continue":({"job_id"},lambda:self.continue_job(**args)),
                "native_output_read":({"job_id","name","offset","length"},lambda:self.read_output(**args))}
        try:
            if tool not in routes or not isinstance(args,dict):raise Rejected("invalid_local_tool")
            allowed,fn=routes[tool]
            required={"native_receipt":{"request_id"},"native_result":{"job_id"},"native_continue":{"job_id"},"native_output_read":{"job_id","offset","length"}}.get(tool,set())
            if allowed is not None and (set(args)-allowed or not required<=set(args)):raise Rejected("invalid_local_tool_arguments")
            return fn()
        except Rejected as e:return {"code":e.code,"origin":self.origin}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("db",type=Path);subs=p.add_subparsers(dest="action",required=True)
    subs.add_parser("init");subs.add_parser("capabilities")
    a=subs.add_parser("put");a.add_argument("file",type=Path)
    a=subs.add_parser("call");a.add_argument("tool");a.add_argument("arguments",type=Path)
    a=p.parse_args()
    j=Jobs(a.db,create=a.action=="init")
    try:
        if a.action=="init":out={"origin":j.origin,"runtime_build":j.pinned_build,"execution_profile":PROFILE,"state":"initialized"}
        elif a.action=="capabilities":out=j.capabilities()
        elif a.action=="put":
            with a.file.open("rb") as f:data=f.read(DATASET_MAX+1)
            out=j.put(data)
        else:out=j.call(a.tool,json.loads(a.arguments.read_text()))
        print(json.dumps(out,indent=2,ensure_ascii=False))
    finally:j.close()
if __name__=="__main__":main()
