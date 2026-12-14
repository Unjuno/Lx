"""CPU-only, explicit reviewed local execution coordinator.

One durable slot across the named local stores when callers use this one
coordinator. No background work, remote calls, unreviewed Linux execution,
automatic rerouting, or bypass of existing runner limits.
"""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sqlite3
import stat

import lx_local as local
import linux_cpu as lc
from linux_cpu_portable import prepare_plan as linux_plan, run as linux_run, SCOPE
from linux_cpu_science import ScienceLedger
from linux_cpu_engineering import EngineeringLedger
from linux_cpu_analysis import AnalysisLedger
from native_jobs import Jobs
from portable_plan import validate_request, select, load_json, exact
from workflow_plan import canonical, sha, HASH, IDENT, check_result
from native_cli import export_output

SCHEMA="lx.cpu_request/v1"
PLAN="lx.cpu_release_plan/v1"
DB_SCHEMA="lx.cpu_coordinator/v1"
MAX_REQUESTS=4096
CLASSES={"base":lc.Ledger,"science-plus":ScienceLedger,"engineering-v1":EngineeringLedger,"analysis-v1":AnalysisLedger}

def valid(rx,x):return isinstance(x,str) and rx.fullmatch(x) is not None
def need_private(path):
    s=Path(path).lstat()
    if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077:
        raise ValueError("private regular coordinator file required")

def review(intent):
    return sha(canonical(intent))

def compile_request(spec,targets,base):
    """Create an exact, explicitly selected action; never submit or register data."""
    exact(spec,{"schema","target","request","datasets","bundles","bindings","qualification_refs"},"CPU request")
    if spec["schema"]!=SCHEMA or not isinstance(spec["target"],str) or spec["target"] not in targets:
        raise ValueError("unknown CPU target")
    req=spec["request"];validate_request(req)
    t=targets[spec["target"]]
    if req["allowed_targets"]!=[t["id"]]:raise ValueError("explicit single allowed target required")
    for name in ("datasets","bundles","bindings","qualification_refs"):
        if not isinstance(spec[name],list):raise ValueError("invalid "+name)
    if t["profile"]==local.NATIVE:
        if spec["bindings"]:raise ValueError("native uses registered datasets, not file bindings")
        refs=[]
        for ref in spec["qualification_refs"]:
            exact(ref,{"probe","db"},"qualification reference")
            if not all(isinstance(ref[k],str) and ref[k] for k in ("probe","db")):
                raise ValueError("invalid qualification reference")
            path=(Path(base)/ref["db"]).resolve()
            if path!=Path(t["db"]):raise ValueError("qualification must refer to selected native store")
            refs.append((Path(base)/ref["probe"],path))
        nt={k:t[k] for k in ("id","profile","origin","runtime_build")}
        nt.update(scope="local_native",datasets=spec["datasets"],bundles=spec["bundles"])
        selected=select(req,[nt],refs)
        if selected["state"]!="planned":raise ValueError("native selection held: "+canonical(selected["considered"]))
        args=selected["action"]["arguments"]
        with local.open_target(t) as j:
            specs,fuel=j._validate(args);j._inputs(args);bundles=j._resources(args)
            fp=sha(canonical(args))
            manifest=j._manifest(args,fp,specs,fuel,bundles)
        action={"kind":"native","arguments":args,"stage":selected["workflow"]["steps"][0],
                "expected_manifest":manifest,"expected_fingerprint":fp,"evidence":selected["considered"][0]["evidence"]}
    else:
        if spec["datasets"] or spec["bundles"] or spec["qualification_refs"]:
            raise ValueError("Linux uses explicit reviewed local file bindings")
        lt={k:t[k] for k in ("id","profile","variant","origin","runtime_build")};lt["scope"]=SCOPE
        compiled,source=linux_plan(req,lt)
        bindings={}
        for b in spec["bindings"]:
            exact(b,{"name","path"},"Linux file binding")
            if not isinstance(b["name"],str) or b["name"] in bindings or not isinstance(b["path"],str):
                raise ValueError("invalid local input binding")
            bindings[b["name"]]=b["path"]
        if set(bindings)!={f["name"] for f in req["inputs"]}:raise ValueError("input binding names mismatch")
        files=[]
        for f in req["inputs"]:
            raw=lc.bounded_read(Path(base)/bindings[f["name"]],f["bytes"])
            if len(raw)!=f["bytes"] or lc.digest(raw)!=f["sha256"]:raise ValueError("portable input identity mismatch")
            files.append({"name":f["name"],"bytes":len(raw),"sha256":f["sha256"]})
        with local.open_target(t):pass
        manifest={"schema":"lx.linux_cpu_job/v1","profile":lc.PROFILE,"origin":t["origin"],
                  "runtime_build":t["runtime_build"],"request_id":req["request_id"],
                  "source_sha256":lc.digest(source),"inputs":files,"outputs":req["outputs"]}
        action={"kind":"linux","target":lt,"review_sha256":compiled["review_sha256"],
                "expected_manifest":manifest,"expected_fingerprint":sha(canonical(manifest))}
    intent={"schema":PLAN,"request_id":req["request_id"],"target":t,"request":req,"action":action,
            "network_calls":0,"automatic_fallback":False,"operator_review_required":True}
    return {**intent,"approval_sha256":review(intent)}

def verify_plan(p):
    if not isinstance(p,dict) or p.get("schema")!=PLAN or not valid(HASH,p.get("approval_sha256")):
        raise ValueError("invalid execution plan")
    if review({k:v for k,v in p.items() if k!="approval_sha256"})!=p["approval_sha256"]:
        raise ValueError("execution plan digest mismatch")

class Coordinator:
    def __init__(self,path,targets,create=False):
        self.path=Path(path).absolute();self.targets=targets
        if self.path.is_symlink():raise ValueError("coordinator symlink")
        for t in targets.values():
            db=Path(t["db"])
            if self.path.resolve()==db.resolve() or self.path.exists() and os.path.samefile(self.path,db):
                raise ValueError("coordinator and backend databases must differ")
        if create:
            fd=os.open(self.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        need_private(self.path)
        self.db=sqlite3.connect(self.path.as_uri()+"?mode=rw",uri=True,timeout=10)
        self.db.row_factory=sqlite3.Row;self.db.execute("PRAGMA synchronous=FULL")
        value=canonical(targets)
        try:
            if create:
                self.db.executescript("""
                CREATE TABLE coordinator(id INTEGER PRIMARY KEY CHECK(id=1),schema TEXT NOT NULL,registry TEXT NOT NULL,registry_sha TEXT NOT NULL);
                CREATE TABLE requests(request_id TEXT PRIMARY KEY,approval TEXT NOT NULL,plan TEXT NOT NULL,
                   state TEXT NOT NULL CHECK(state IN ('held','succeeded','failed')),
                   result TEXT,result_sha TEXT);
                CREATE UNIQUE INDEX one_held ON requests(state) WHERE state='held';
                """)
                with self.tx():self.db.execute("INSERT INTO coordinator VALUES(1,?,?,?)",(DB_SCHEMA,value,sha(value)))
            row=self.db.execute("SELECT * FROM coordinator WHERE id=1").fetchone()
            if row is None or (row["schema"],row["registry"],row["registry_sha"])!=(DB_SCHEMA,value,sha(value)):
                raise ValueError("coordinator registry is pinned")
        except BaseException:self.db.close();raise
    def close(self):self.db.close()
    @contextmanager
    def tx(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:yield;self.db.commit()
        except BaseException:self.db.rollback();raise
    def _row(self,rid):
        if not valid(IDENT,rid):raise ValueError("invalid common request ID")
        r=self.db.execute("SELECT * FROM requests WHERE request_id=?",(rid,)).fetchone()
        if r is None:raise ValueError("unknown common request")
        p=json.loads(r["plan"]);verify_plan(p)
        if p["request_id"]!=rid or p["approval_sha256"]!=r["approval"] or p["target"]!=self.targets.get(p["target"]["id"]):
            raise ValueError("coordinator plan identity mismatch")
        if (r["result"] is None)!=(r["state"]=="held"):
            raise ValueError("coordinator terminal state mismatch")
        result=None
        if r["result"] is not None:
            if sha(r["result"])!=r["result_sha"]:raise ValueError("coordinator result integrity")
            result=json.loads(r["result"])
            if result["state"]!=r["state"]:raise ValueError("coordinator result state mismatch")
        return r,p,result
    def result(self,rid):
        r,p,result=self._row(rid)
        return {"request_id":rid,"target":p["target"]["id"],"origin":p["target"]["origin"],
                "runtime_build":p["target"]["runtime_build"],"approval_sha256":r["approval"],"state":r["state"],
                "result":result,"automatic_replay":False,"execution_started_by_read":False}
    def status(self):
        rows=[dict(r) for r in self.db.execute("SELECT state,count(*) AS count FROM requests GROUP BY state")]
        held=self.db.execute("SELECT request_id FROM requests WHERE state='held'").fetchone()
        return {"schema":DB_SCHEMA,"counts":rows,"slot_held":held[0] if held else None,
                "capacity":MAX_REQUESTS,"scope":"one_coordinator_only","inventory":local.inventory(self.targets)}
    def reserve(self,p):
        verify_plan(p);rid=p["request_id"]
        if p["target"]!=self.targets.get(p["target"]["id"]):raise ValueError("target not pinned")
        with self.tx():
            old=self.db.execute("SELECT approval FROM requests WHERE request_id=?",(rid,)).fetchone()
            if old:
                if old[0]!=p["approval_sha256"]:raise ValueError("common request idempotency conflict")
                return False
            if self.db.execute("SELECT 1 FROM requests WHERE state='held'").fetchone():
                raise ValueError("global coordinator slot held")
            if self.db.execute("SELECT count(*) FROM requests").fetchone()[0]>=MAX_REQUESTS:
                raise ValueError("coordinator retention full")
            # Read all participating stores. This is conservative and cannot
            # serialize external callers bypassing this coordinator.
            inv=local.inventory(self.targets)["targets"]
            for row in inv:
                if row["slot_held"] or row["jobs_by_state"].get("queued",0):
                    raise ValueError("existing backend work present: "+row["target"])
                if row["target"]==p["target"]["id"]:
                    if row["retained_jobs"]>=row["retained_jobs_max"]:
                        raise ValueError("backend retention full")
                    if row["receipt_history_max"] is not None and row["receipt_count"]>=row["receipt_history_max"]:
                        raise ValueError("backend receipt history full")
                    outbytes=sum(x["max_bytes"] for x in p["request"]["outputs"])
                    if row["store_bytes_max"] is not None and row["logical_blob_bytes"]+outbytes>row["store_bytes_max"]:
                        raise ValueError("conservative output headroom insufficient")
                    if row["filesystem_free_bytes"]<outbytes:
                        raise ValueError("filesystem headroom insufficient")
            # Refuse adoption of a preexisting backend request from outside
            # this coordinator, even if the ID happens to be identical.
            t=p["target"];a=p["action"]
            with local.open_target(t) as j:
                if a["kind"]=="native":
                    receipt=j.receipt(a["arguments"]["request_id"])
                    if receipt.get("code")!="receipt_not_found":raise ValueError("backend request already exists")
                elif j.db.execute("SELECT 1 FROM jobs WHERE request_id=?",(p["request_id"],)).fetchone():
                    raise ValueError("backend request already exists")
            self.db.execute("INSERT INTO requests VALUES(?,?,?,'held',NULL,NULL)",(rid,p["approval_sha256"],canonical(p)))
            return True
    def _terminal(self,p):
        """Read and verify original backend terminal evidence; no launch."""
        t=p["target"];a=p["action"]
        with local.open_target(t) as j:
            if a["kind"]=="native":
                receipt=j.receipt(a["arguments"]["request_id"],a["expected_fingerprint"])
                if "code" in receipt:return None,"receipt_not_found"
                result=j.result(receipt["job_id"])
                if result.get("execution_manifest")!=a["expected_manifest"]:return None,"manifest_mismatch"
                if result["state"]=="queued":return None,"queued"
                if result["state"]=="running" or result.get("stop_observed") is not True:return None,"stop_not_observed"
                verdict=check_result(result,receipt,a["stage"],a["arguments"],t["runtime_build"])
                if verdict not in ("completed","failed"):return None,"unverified_terminal_"+verdict
            else:
                row=j.db.execute("SELECT job_id FROM jobs WHERE request_id=?",(p["request_id"],)).fetchone()
                if row is None:return None,"receipt_not_found"
                result=j.result(row[0])
                if result["manifest"]!=a["expected_manifest"] or result["request_fingerprint"]!=a["expected_fingerprint"]:
                    return None,"manifest_mismatch"
                if result["state"] not in ("succeeded","failed") or result.get("stop_observed") is not True:return None,"stop_not_observed"
            if result.get("retention")=="purged" or not result.get("result_sha256") or not isinstance(result.get("result"),dict):
                return None,"terminal_result_unavailable"
            if result["state"]=="succeeded":
                local.verified_outputs(j,t,result)
            return result,None
    def collect(self,rid):
        with self.tx():
            r,p,old=self._row(rid)
            if old is not None:return self.result(rid)
            result,reason=self._terminal(p)
            if result is None:return {**self.result(rid),"reason":reason}
            body=canonical(result)
            if self.db.execute("UPDATE requests SET state=?,result=?,result_sha=? WHERE request_id=? AND state='held'",
                    (result["state"],body,sha(body),rid)).rowcount!=1:
                raise ValueError("coordinator terminal commit mismatch")
            return self.result(rid)
    def _native_continue(self,p):
        a=p["action"];t=p["target"];j=Jobs(t["db"])
        try:
            if (j.origin,j.pinned_build,j.build)!=(t["origin"],t["runtime_build"],t["runtime_build"]):
                raise ValueError("native runtime identity changed")
            receipt=j.receipt(a["arguments"]["request_id"],a["expected_fingerprint"])
            if receipt.get("state")=="queued":
                if j.result(receipt["job_id"])["execution_manifest"]!=a["expected_manifest"]:
                    raise ValueError("queued manifest mismatch")
                j.continue_job(receipt["job_id"])
        finally:j.close()
    def run(self,spec,base,approval,home=None):
        # Explicit review binds the whole compiled request. Existing claims
        # are read/reconciled only; they do not cause another submit.
        p=compile_request(spec,self.targets,base)
        if approval!=p["approval_sha256"]:raise ValueError("review digest mismatch")
        rid=p["request_id"];t=p["target"];a=p["action"]
        # Verify executable runtime before creating durable intent. Linux
        # requires an explicit installation location; no discovery/fallback.
        if a["kind"]=="linux":
            if home is None:raise ValueError("explicit Linux runtime home required")
            j=CLASSES[t["variant"]](home,t["db"])
        else:
            if home is not None:raise ValueError("native runtime is supplied by verified local environment")
            # Fail before the durable claim if pinned guest artifacts are absent.
            from native_engine import verify_runtime
            verify_runtime()
            j=Jobs(t["db"])
            if j.build!=j.pinned_build:
                j.close();raise ValueError("native runtime build changed")
        try:
            observed_build=j.pinned_build if a["kind"]=="native" else j.build
            if (j.origin,observed_build)!=(t["origin"],t["runtime_build"]):raise ValueError("backend identity changed")
            fresh=self.reserve(p)
            if fresh:
                try:
                    if a["kind"]=="native":
                        j.submit(a["arguments"])
                    else:
                        linux_run(j,p["request"],a["target"],spec["bindings"],Path(base),a["review_sha256"])
                except Exception:
                    # Missing receipt after a durable intent cannot be
                    # interpreted as permission to send again.
                    return {**self.result(rid),"reason":"backend_outcome_unknown"}
        finally:j.close()
        # Only the first explicit run advances its own queued native job.
        # Existing common IDs need an explicit resume, never another submit.
        if fresh and a["kind"]=="native":
            try:self._native_continue(p)
            except Exception:return {**self.result(rid),"reason":"native_outcome_unknown"}
        return self.collect(rid)
    def resume(self,rid):
        r,p,result=self._row(rid)
        if result is not None:return self.result(rid)
        collected=self.collect(rid)
        if collected["state"]!="held":return collected
        if p["action"]["kind"]=="native" and collected.get("reason")=="queued":
            try:self._native_continue(p)
            except Exception:return {**self.result(rid),"reason":"native_outcome_unknown"}
        return self.collect(rid)
    def export(self,rid,name,dest):
        r,p,saved=self._row(rid)
        if r["state"]!="succeeded":raise ValueError("no completed successful common request")
        t=p["target"]
        with local.open_target(t) as j:
            if j.result(saved["job_id"])!=saved:raise ValueError("original result changed or purged")
            local.verified_outputs(j,t,saved)
            if t["profile"]==local.NATIVE:return export_output(j,saved["job_id"],dest,name)
            return j.export(saved["job_id"],name,dest)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("registry",type=Path)
    sub=p.add_subparsers(dest="command",required=True)
    a=sub.add_parser("plan");a.add_argument("spec",type=Path)
    a=sub.add_parser("init");a.add_argument("coordinator",type=Path)
    a=sub.add_parser("status");a.add_argument("coordinator",type=Path)
    a=sub.add_parser("run");a.add_argument("coordinator",type=Path);a.add_argument("spec",type=Path)
    a.add_argument("--reviewed-sha256",required=True);a.add_argument("--home",type=Path)
    for cmd in ("result","resume","export"):
        a=sub.add_parser(cmd);a.add_argument("coordinator",type=Path);a.add_argument("request_id")
        if cmd=="export":a.add_argument("name");a.add_argument("destination",type=Path)
    a=p.parse_args();targets=local.registry(load_json(a.registry),a.registry.resolve().parent)
    if a.command=="plan":
        out=compile_request(load_json(a.spec),targets,a.spec.resolve().parent)
    else:
        j=Coordinator(a.coordinator,targets,create=a.command=="init")
        try:
            if a.command in ("init","status"):out=j.status()
            elif a.command=="run":out=j.run(load_json(a.spec),a.spec.resolve().parent,a.reviewed_sha256,a.home)
            elif a.command=="result":out=j.result(a.request_id)
            elif a.command=="resume":out=j.resume(a.request_id)
            else:out=j.export(a.request_id,a.name,a.destination)
        finally:j.close()
    print(json.dumps(out,indent=2,sort_keys=True,ensure_ascii=False))
    return 3 if out.get("state")=="held" else 1 if out.get("state")=="failed" else 0
if __name__=="__main__":raise SystemExit(main())
