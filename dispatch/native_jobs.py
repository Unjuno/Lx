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
RECEIPTS_MAX=65536
SCHEMA_VERSION=2

def process_scope():
    """Local Linux scope only. No elapsed-time or operator-assertion proof."""
    boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    if not re.fullmatch(r"[0-9a-f-]{36}",boot):raise ValueError("unsupported_boot_identity")
    return {"boot_id":boot,"pid_namespace":os.stat("/proc/self/ns/pid").st_ino}

def process_start(pid):
    raw=Path("/proc",str(pid),"stat").read_text()
    if raw.split(" ",1)[0]!=str(pid):raise ValueError("process_identity_mismatch")
    fields=raw[raw.rfind(")")+2:].split()
    if len(fields)<20 or not fields[19].isdigit():raise ValueError("unsupported_process_identity")
    return int(fields[19])

def owner_identity():
    try:return {**process_scope(),"pid":os.getpid(),"start_ticks":process_start(os.getpid())}
    except (OSError,ValueError):return None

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
            self.schema_version=self._schema_version()
            if create:self.migrate()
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
    def _schema_version(self):
        found=self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='native_schema'").fetchone()
        if not found:return 1
        row=self.db.execute("SELECT version FROM native_schema WHERE id=1").fetchone()
        if row is None or row[0]!=SCHEMA_VERSION:raise Rejected("unsupported_store_schema")
        return row[0]
    def _lifecycle(self):
        self.schema_version=self._schema_version()
        if self.schema_version!=SCHEMA_VERSION:raise Rejected("store_migration_required")
    def migrate(self):
        """Add metadata without changing origin/build or launching any guest.

        Old blobs are pinned conservatively because their original purpose is
        unknown. The operator must explicitly release them before collection.
        """
        with self.tx():
            version=self._schema_version()
            if version==SCHEMA_VERSION:
                self.schema_version=version
                return {"schema_version":version,"changed":False,"origin":self.origin}
            self.db.execute("CREATE TABLE native_schema (id INTEGER PRIMARY KEY CHECK(id=1),version INTEGER NOT NULL)")
            self.db.execute("INSERT INTO native_schema VALUES(1,?)",(SCHEMA_VERSION,))
            self.db.execute("CREATE TABLE blob_pins (sha TEXT PRIMARY KEY REFERENCES blobs(sha))")
            self.db.execute("INSERT INTO blob_pins SELECT sha FROM blobs")
            self.db.execute("CREATE TABLE retired_jobs (seq INTEGER NOT NULL UNIQUE,job_id TEXT PRIMARY KEY,request_id TEXT NOT NULL UNIQUE,fingerprint TEXT NOT NULL,record TEXT NOT NULL,record_sha TEXT NOT NULL,purged_at INTEGER NOT NULL)")
            self.db.execute("CREATE TABLE execution_owners (job_id TEXT PRIMARY KEY REFERENCES jobs(job_id) ON DELETE CASCADE,attempt_id TEXT NOT NULL,evidence TEXT NOT NULL,evidence_sha TEXT NOT NULL)")
        self.schema_version=SCHEMA_VERSION
        return {"schema_version":SCHEMA_VERSION,"changed":True,"origin":self.origin,
                "runtime_build":self.pinned_build,"existing_blobs_pinned":True}
    def capabilities(self):
        if self.engine is None:self.engine=Engine()
        if self.engine.build!=self.pinned_build or self.engine.build!=self.build:
            raise Rejected("runtime_build_mismatch")
        return {**self.engine.capabilities(),"origin":self.origin,"active_slots":1,"queue_max":QUEUE_MAX,
                "jobs_max":JOBS_MAX,"store_bytes_max":STORE_MAX,"dataset_bytes_max":DATASET_MAX,
                "result_retention":"archived_until_explicit_purge","automatic_replay":False,"scope":"local_database_only",
                "store_schema_version":self.schema_version,"receipt_history_max":RECEIPTS_MAX,
                "lifecycle":{"explicit_migration":True,"queued_cancel":True,"terminal_purge":True,
                             "unreferenced_blob_gc":True,"process_stop_reconciliation":"linux_same_boot_pid_namespace"}}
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
        with self.tx():
            self.schema_version=self._schema_version()
            sha=self._store(data)
            if self.schema_version==SCHEMA_VERSION:
                self.db.execute("INSERT OR IGNORE INTO blob_pins VALUES(?)",(sha,))
        return {"dataset_id":sha,"sha256":sha,"bytes":len(data),"origin":self.origin,"pinned":True}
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
        if not isinstance(opts,dict) or set(opts)-{"retain_result","fuel","datasets","outputs","artifact","artifact_limit","dependencies","project","scratch_bytes"}:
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
        scratch=opts.get("scratch_bytes",0)
        if not integer(scratch,0,8*1024*1024):raise Rejected("invalid_scratch_bytes")
        if "dependencies" in opts and (not isinstance(opts["dependencies"],list) or not 1<=len(opts["dependencies"])<=4):
            raise Rejected("invalid_dependencies")
        if "project" in opts and not isinstance(opts["project"],dict):raise Rejected("invalid_project")
        return specs,fuel
    def _resources(self,a):
        opts=a.get("inputs",{})
        if "dependencies" not in opts and "project" not in opts:return []
        from native_bundles import prepare_bundles
        try:return prepare_bundles(opts.get("dependencies",[]),opts.get("project"),self._blob)
        except ValueError as e:
            if isinstance(e,Rejected):raise
            raise Rejected(str(e)) from e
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
    def _manifest(self,a,fingerprint,specs,fuel,bundles=None):
        opts=a.get("inputs",{})
        m={"schema":"lx.native.execution/v1","execution_profile":PROFILE,"runtime":"local-wasmtime",
           "origin":self.origin,"runtime_build":self.pinned_build,"request_fingerprint":fingerprint,
           "source_sha256":digest(a["code"].encode("utf-8")),"source_bytes":len(a["code"].encode("utf-8")),
           "result_retention":"archived","python_version":"3.15.2","abi":"wasm32-wasip1-reactor",
           "fuel_metric":"wasmtime_instruction_fuel","limits":{"fuel":fuel,"guest_linear_memory_bytes":MEMORY_MAX,
             "guest_deadline_s":DEADLINE,"stdout_bytes":STDOUT_MAX,"stderr_bytes":STDERR_MAX,
             "scratch_bytes":opts.get("scratch_bytes",0)}}
        if bundles:
            from native_bundles import bundle_manifest
            m.update(bundle_manifest(bundles))
        if opts.get("scratch_bytes",0):
            m["scratch"]={"max_stored_bytes":opts["scratch_bytes"],"mount":"/scratch",
                          "fresh_per_job":True,"host_staging_bytes_max":MEMORY_MAX}
        if "datasets" in opts:m["datasets"]=[{"name":f["name"],"dataset_id":f["dataset_id"],"offset_bytes":f["offset"],"length_bytes":f["length"],"sha256":f["sha256"]} for f in opts["datasets"]]
        if "dataset_id" in a:m["dataset"]={"dataset_id":a["dataset_id"],"offset_bytes":a["offset"],"length_bytes":a["length"]}
        if opts.get("artifact")=="binary":m["artifact"]={"mime_type":"application/octet-stream","max_bytes":specs[0]["max_bytes"]}
        elif specs:m["outputs"]=[{"name":s["name"],"mime_type":"application/octet-stream","max_bytes":s["max_bytes"]} for s in specs]
        return m
    def _retired(self,**lookup):
        self.schema_version=self._schema_version()
        if self.schema_version!=SCHEMA_VERSION:return None
        key,value=next(iter(lookup.items()))
        if key not in ("job_id","request_id"):raise Rejected("invalid_lookup")
        row=self.db.execute("SELECT * FROM retired_jobs WHERE "+key+"=?",(value,)).fetchone()
        if row is None:return None
        if digest(row["record"].encode("utf-8"))!=row["record_sha"]:raise Rejected("tombstone_integrity")
        r=json.loads(row["record"])
        if any(r[k]!=row[k] for k in ("job_id","request_id","fingerprint","seq","purged_at")) or r["state"] not in ("succeeded","failed"):
            raise Rejected("tombstone_integrity")
        return r
    def _row(self,job_id):
        if not matches(ID,job_id):raise Rejected("invalid_job_id")
        r=self.db.execute("SELECT * FROM jobs WHERE job_id=?",(job_id,)).fetchone()
        if r is None:r=self._retired(job_id=job_id)
        if r is None:raise Rejected("unknown_job")
        return r
    def _info(self,r,include_result=False):
        m=json.loads(r["manifest"])
        if m.get("request_fingerprint")!=r["fingerprint"] or m.get("runtime_build")!=self.pinned_build or m.get("origin")!=self.origin:
            raise Rejected("manifest_integrity")
        result={"origin":self.origin,"execution_profile":PROFILE,"job_id":r["job_id"],"state":r["state"],
                "submitted_at":r["submitted_at"],"execution_manifest":m,
                "stop_observed":r["state"] in ("succeeded","failed"),"automatically_replayed":False,
                "execution_started":r["attempt_id"] is not None}
        for k in ("attempt_id","started_at","finished_at"):
            if r[k] is not None:result[k]=r[k]
        if r["state"]=="running":result["slot_held"]=True
        if "purged_at" in r.keys():
            result.update({"retention":"purged","result_available":False,"purged_at":r["purged_at"],
                           "previous_result_sha256":r.get("previous_result_sha256")})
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
            if prior is None:prior=self._retired(request_id=a["request_id"])
            if prior:
                if prior["fingerprint"]!=fingerprint:raise Rejected("idempotency_conflict")
                return self._info(prior)
            if self.db.execute("SELECT count(*) FROM jobs").fetchone()[0]>=JOBS_MAX:raise Rejected("request_history_full")
            if self.db.execute("SELECT count(*) FROM jobs WHERE state='queued'").fetchone()[0]>=QUEUE_MAX:raise Rejected("queue_full")
            self._inputs(a)  # verify current immutable bytes before accepting
            bundles=self._resources(a)
            job_id=uuid.uuid4().hex
            manifest=canonical(self._manifest(a,fingerprint,specs,fuel,bundles))
            if self.schema_version==SCHEMA_VERSION:
                count=self.db.execute("SELECT (SELECT count(*) FROM jobs)+(SELECT count(*) FROM retired_jobs)").fetchone()[0]
                if count>=RECEIPTS_MAX:raise Rejected("receipt_history_full")
                seq=self.db.execute("SELECT coalesce(max(seq),0)+1 FROM (SELECT seq FROM jobs UNION ALL SELECT seq FROM retired_jobs)").fetchone()[0]
                self.db.execute("INSERT INTO jobs(seq,job_id,request_id,fingerprint,payload,manifest,state,submitted_at) VALUES(?,?,?,?,?,?,'queued',?)",
                                (seq,job_id,a["request_id"],fingerprint,payload,manifest,now()))
            else:
                self.db.execute("INSERT INTO jobs(job_id,request_id,fingerprint,payload,manifest,state,submitted_at) VALUES(?,?,?,?,?,'queued',?)",
                                (job_id,a["request_id"],fingerprint,payload,manifest,now()))
            return self._info(self._row(job_id))
    def receipt(self,request_id,expected_fingerprint=None):
        if not matches(REQUEST,request_id) or expected_fingerprint is not None and not matches(HASH,expected_fingerprint):
            raise Rejected("invalid_request")
        r=self.db.execute("SELECT * FROM jobs WHERE request_id=?",(request_id,)).fetchone()
        if r is None:r=self._retired(request_id=request_id)
        if r is None:return {"code":"receipt_not_found","safe_to_retry":False}
        if expected_fingerprint is not None and r["fingerprint"]!=expected_fingerprint:raise Rejected("receipt_fingerprint_mismatch")
        info=self._info(r)
        return {"origin":self.origin,"execution_profile":PROFILE,"request_id":request_id,"request_fingerprint":r["fingerprint"],
                "job_id":r["job_id"],"state":r["state"],"stop_observed":info["stop_observed"],
                "execution_started":info["execution_started"],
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
            self.schema_version=self._schema_version()
            r=self._row(job_id)
            if r["state"]!="queued":return self._info(r,True)
            if self.db.execute("SELECT 1 FROM jobs WHERE state='running'").fetchone():
                raise Rejected("slot_held")
            first=self.db.execute("SELECT job_id FROM jobs WHERE state='queued' ORDER BY seq LIMIT 1").fetchone()
            if first["job_id"]!=job_id:raise Rejected("not_queue_head")
            a=json.loads(r["payload"])
            if digest(r["payload"].encode("utf-8"))!=r["fingerprint"]:raise Rejected("payload_integrity")
            specs,fuel=self._validate(a)
            bundles=self._resources(a)
            if canonical(self._manifest(a,r["fingerprint"],specs,fuel,bundles))!=r["manifest"]:raise Rejected("manifest_integrity")
            inputs=self._inputs(a)
            attempt=uuid.uuid4().hex
            self.db.execute("UPDATE jobs SET state='running',attempt_id=?,started_at=? WHERE job_id=? AND state='queued'",(attempt,now(),job_id))
            if self.schema_version==SCHEMA_VERSION:
                evidence=canonical(owner_identity())
                self.db.execute("INSERT INTO execution_owners VALUES(?,?,?,?)",(job_id,attempt,evidence,digest(evidence.encode("utf-8"))))
        # A committed claim exists before the call. Uncertain host errors and
        # terminal persistence failures deliberately leave the running row held.
        try:
            extensions={}
            if bundles:extensions["bundles"]=bundles
            if a.get("inputs",{}).get("scratch_bytes",0):extensions["scratch_bytes"]=a["inputs"]["scratch_bytes"]
            result,outputs,failure=self.engine.run(a["code"],inputs,specs,fuel,**extensions)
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
        if r["state"]!="succeeded" or r.get("retention")=="purged":raise Rejected("artifact_unavailable")
        result=r["result"]
        m=result.get("binary_artifact") if name is None else next((x for x in result.get("binary_outputs",[]) if x["name"]==name),None)
        if not m:raise Rejected("artifact_unavailable")
        raw=self._blob(m["sha256"])
        if len(raw)!=m["bytes"] or m["dataset_id"]!=m["sha256"]:raise Rejected("artifact_integrity")
        if offset>len(raw)-length:raise Rejected("invalid_artifact_range")
        chunk=raw[offset:offset+length]
        return {**m,"origin":self.origin,"job_id":job_id,"attempt_id":r["attempt_id"],"offset":offset,"length":length,
                "chunk_sha256":digest(chunk),"base64":base64.b64encode(chunk).decode("ascii")}
    def _references(self):
        """Roots in retained job requests/results; tombstones release contents."""
        roots=set()
        def add(value):
            if not matches(HASH,value):raise Rejected("reference_integrity")
            roots.add(value)
        for row in self.db.execute("SELECT * FROM jobs"):
            if digest(row["payload"].encode("utf-8"))!=row["fingerprint"]:raise Rejected("payload_integrity")
            self._info(row,True)
            a=json.loads(row["payload"]);opts=a.get("inputs",{})
            if "dataset_id" in a:add(a["dataset_id"])
            for item in opts.get("datasets",[]):add(item["dataset_id"])
            for item in opts.get("dependencies",[]):add(item["dataset_id"])
            if "project" in opts:add(opts["project"]["dataset_id"])
            if row["result"] is not None:
                out=json.loads(row["result"]).get("result",{})
                for item in out.get("binary_outputs",[]):add(item["dataset_id"])
                if "binary_artifact" in out:add(out["binary_artifact"]["dataset_id"])
        return roots
    def stats(self):
        self.schema_version=self._schema_version()
        states={r["state"]:r["n"] for r in self.db.execute("SELECT state,count(*) AS n FROM jobs GROUP BY state")}
        blob=self.db.execute("SELECT count(*),coalesce(sum(bytes),0) FROM blobs").fetchone()
        retired=0;pinned=0
        if self.schema_version==SCHEMA_VERSION:
            retired=self.db.execute("SELECT count(*) FROM retired_jobs").fetchone()[0]
            pinned=self.db.execute("SELECT count(*) FROM blob_pins").fetchone()[0]
        return {"origin":self.origin,"execution_profile":PROFILE,"runtime_build":self.pinned_build,
                "current_build_matches":self.build==self.pinned_build,"schema_version":self.schema_version,
                "jobs_by_state":states,"retained_jobs":sum(states.values()),"retired_receipts":retired,
                "receipt_count":sum(states.values())+retired,"jobs_max":JOBS_MAX,"receipt_history_max":RECEIPTS_MAX,
                "queue_max":QUEUE_MAX,"slot_held":states.get("running",0)>0,"blob_count":blob[0],
                "logical_blob_bytes":blob[1],"store_bytes_max":STORE_MAX,"pinned_blob_count":pinned,
                "sqlite_file_bytes":self.path.stat().st_size,"automatic_replay":False}
    def list_jobs(self,limit=50,before=None):
        self.schema_version=self._schema_version()
        if not integer(limit,1,100) or before is not None and not integer(before,1,2**63-1):
            raise Rejected("invalid_list_range")
        bound=before if before is not None else 2**63-1
        query="SELECT seq,job_id FROM jobs"
        if self.schema_version==SCHEMA_VERSION:query+=" UNION ALL SELECT seq,job_id FROM retired_jobs"
        rows=self.db.execute("SELECT * FROM ("+query+") WHERE seq<? ORDER BY seq DESC LIMIT ?",(bound,limit+1)).fetchall()
        out=[]
        for row in rows[:limit]:
            info=self._info(self._row(row["job_id"]))
            info.pop("execution_manifest",None)
            info["seq"]=row["seq"]
            out.append(info)
        return {"origin":self.origin,"jobs":out,"next_before":out[-1]["seq"] if len(rows)>limit else None}
    def cancel(self,job_id,reason="operator_cancelled"):
        self._lifecycle()
        if not isinstance(reason,str) or not 1<=len(reason.encode("utf-8"))<=256 or any(ord(c)<32 for c in reason):
            raise Rejected("invalid_cancellation_reason")
        with self.tx():
            r=self._row(job_id)
            if r["state"] in ("succeeded","failed"):return self._info(r,True)
            if r["state"]!="queued":raise Rejected("running_job_cannot_be_cancelled")
            outcome={"state":"failed","error":"cancelled","result":{"exit_code":None,
                     "termination":"cancelled_before_execution","execution_started":False,"reason":reason,
                     "stdout":"","stderr":"","stdout_truncated":False,"stderr_truncated":False}}
            body=canonical(outcome)
            self.db.execute("UPDATE jobs SET state='failed',finished_at=?,result=?,result_sha=? WHERE job_id=? AND state='queued'",
                            (now(),body,digest(body.encode("utf-8")),job_id))
        return self.result(job_id)
    def purge(self,job_id):
        """Explicitly discard terminal payload/logs while keeping idempotency.

        This is logical reclamation, not secure erasure of SQLite free pages.
        Remaining consumers and pins continue to protect shared blob contents.
        """
        self._lifecycle()
        with self.tx():
            row=self._row(job_id)
            if "purged_at" in row.keys():return self._info(row,True)
            if row["state"] not in ("succeeded","failed"):raise Rejected("job_not_terminal")
            self._info(row,True)
            r=dict(row)
            r["purged_at"]=now();r["previous_result_sha256"]=r["result_sha"]
            r["payload"]=None;r["result"]=None;r["result_sha"]=None
            body=canonical(r)
            self.db.execute("INSERT INTO retired_jobs VALUES(?,?,?,?,?,?,?)",
                            (r["seq"],r["job_id"],r["request_id"],r["fingerprint"],body,digest(body.encode("utf-8")),r["purged_at"]))
            self.db.execute("DELETE FROM jobs WHERE job_id=?",(job_id,))
        return self.result(job_id)
    def release_blob(self,dataset_id):
        self._lifecycle()
        if not matches(HASH,dataset_id):raise Rejected("invalid_dataset_id")
        with self.tx():
            self._blob(dataset_id)
            released=self.db.execute("DELETE FROM blob_pins WHERE sha=?",(dataset_id,)).rowcount==1
        return {"origin":self.origin,"dataset_id":dataset_id,"pin_released":released,
                "deleted":False,"referenced_jobs_protected":True}
    def gc(self):
        self._lifecycle()
        with self.tx():
            roots=self._references()
            roots.update(r[0] for r in self.db.execute("SELECT sha FROM blob_pins"))
            rows=self.db.execute("SELECT sha,bytes FROM blobs").fetchall()
            available={r["sha"] for r in rows}
            if not roots<=available:raise Rejected("referenced_blob_missing")
            victims=[r for r in rows if r["sha"] not in roots]
            self.db.executemany("DELETE FROM blobs WHERE sha=?",[(r["sha"],) for r in victims])
        return {"origin":self.origin,"deleted_blobs":len(victims),
                "reclaimed_logical_bytes":sum(r["bytes"] for r in victims),"protected_blobs":len(roots),
                "physical_file_shrunk":False,"receipt_history_preserved":True}
    def reconcile(self,job_id):
        """Release only after proving the synchronous guest owner has ended.

        Same boot and PID namespace are mandatory. A missing PID, or a changed
        kernel process-start identity, proves that original process is gone.
        A timer, local operator assertion, exception, or lost receipt does not.
        """
        self._lifecycle()
        with self.tx():
            r=self._row(job_id)
            if r["state"]!="running":return self._info(r,True)
            def held(reason):return {**self._info(r),"code":reason,"slot_held":True}
            owner=self.db.execute("SELECT * FROM execution_owners WHERE job_id=?",(job_id,)).fetchone()
            if owner is None:return held("stop_evidence_unavailable")
            if owner["attempt_id"]!=r["attempt_id"] or digest(owner["evidence"].encode("utf-8"))!=owner["evidence_sha"]:
                raise Rejected("owner_evidence_integrity")
            evidence=json.loads(owner["evidence"])
            if not isinstance(evidence,dict) or set(evidence)!={"boot_id","pid_namespace","pid","start_ticks"} or not integer(evidence["pid"],1,2**31-1) or not integer(evidence["start_ticks"],0,2**63-1):
                return held("stop_evidence_unavailable")
            try:scope=process_scope()
            except (OSError,ValueError):return held("stop_evidence_unavailable")
            if any(scope[k]!=evidence[k] for k in ("boot_id","pid_namespace")):
                return held("process_scope_mismatch")
            try:
                observed=process_start(evidence["pid"])
                if observed==evidence["start_ticks"]:return held("owner_process_still_present")
                proof="process_start_changed"
            except FileNotFoundError:proof="owner_process_absent"
            except (OSError,ValueError):return held("stop_evidence_unavailable")
            outcome={"state":"failed","error":"host_process_ended","result":{"exit_code":None,
                     "termination":"owner_process_ended","execution_started":True,
                     "stop_evidence":{"kind":proof,"owner":evidence,"observed_at":now()},
                     "stdout":"","stderr":"","stdout_truncated":False,"stderr_truncated":False}}
            body=canonical(outcome)
            self.db.execute("UPDATE jobs SET state='failed',finished_at=?,result=?,result_sha=? WHERE job_id=? AND state='running' AND attempt_id=?",
                            (now(),body,digest(body.encode("utf-8")),job_id,r["attempt_id"]))
        return self.result(job_id)
    def call(self,tool,args):
        # Small local API, no network. Exact local tool names cannot be used
        # as a silent fallback for existing remote runner_* tools.
        routes={"native_capabilities":(set(),lambda:self.capabilities()),
                "native_submit":(None,lambda:self.submit(args)),
                "native_receipt":({"request_id","expected_fingerprint"},lambda:self.receipt(**args)),
                "native_result":({"job_id"},lambda:self.result(**args)),
                "native_continue":({"job_id"},lambda:self.continue_job(**args)),
                "native_output_read":({"job_id","name","offset","length"},lambda:self.read_output(**args)),
                "native_stats":(set(),lambda:self.stats()),
                "native_list":({"limit","before"},lambda:self.list_jobs(**args)),
                "native_migrate":(set(),lambda:self.migrate()),
                "native_cancel":({"job_id","reason"},lambda:self.cancel(**args)),
                "native_purge":({"job_id"},lambda:self.purge(**args)),
                "native_blob_release":({"dataset_id"},lambda:self.release_blob(**args)),
                "native_gc":(set(),lambda:self.gc()),
                "native_reconcile":({"job_id"},lambda:self.reconcile(**args))}
        try:
            if tool not in routes or not isinstance(args,dict):raise Rejected("invalid_local_tool")
            allowed,fn=routes[tool]
            required={"native_receipt":{"request_id"},"native_result":{"job_id"},"native_continue":{"job_id"},"native_output_read":{"job_id","offset","length"},"native_cancel":{"job_id"},"native_purge":{"job_id"},"native_blob_release":{"dataset_id"},"native_reconcile":{"job_id"}}.get(tool,set())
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
