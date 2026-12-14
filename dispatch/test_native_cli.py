import base64
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from native_cli import export_output, inspect_workflow, main, pack_directory, run_job
from native_engine import PROFILE, build_id
from native_jobs import Jobs, Rejected, digest
from native_workflow_step import run_workflow
from workflow_journal import Journal
from workflow_plan import plan, check_result


class Fake:
    def __init__(self):
        self.build=build_id();self.starts=0;self.fail=False;self.crash=False
    def capabilities(self):return {"execution_profile":PROFILE,"runtime_build":self.build}
    def run(self,code,inputs,specs,fuel,**kw):
        self.starts+=1
        if self.crash:raise RuntimeError("injected host outcome unknown")
        r={"exit_code":1 if self.fail else 0,"stdout":"ok\n","stderr":"",
           "stdout_truncated":False,"stderr_truncated":False,"fuel_used":1}
        return r,{s["name"]:b"x"*s["max_bytes"] for s in specs},"nonzero_exit" if self.fail else None


class CLI(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.path=self.root/"jobs.db";self.engine=Fake()
        self.jobs=Jobs(self.path,self.engine,create=True);self.addCleanup(self.jobs.close)
    def spec(self):
        return {"workflow_id":"cli-workflow","origin":self.jobs.origin,
                "runtime_build":self.jobs.pinned_build,"execution_profile":PROFILE,
                "steps":[{"id":"first","code":"print(1)","outputs":[{"name":"data","max_bytes":8}]},
                         {"id":"second","code":"print(2)","needs":["first"],
                          "datasets":[{"name":"x","from_step":"first","output":"data"}]}]}
    def test_same_run_reopen_and_conflict(self):
        r=run_job(self.jobs,"print(1)","stable")
        self.assertEqual(r["state"],"succeeded")
        reopened=Jobs(self.path,self.engine);self.addCleanup(reopened.close)
        self.assertEqual(run_job(reopened,"print(1)","stable"),r)
        self.assertEqual(self.engine.starts,1)
        with self.assertRaisesRegex(Rejected,"idempotency_conflict"):
            run_job(reopened,"print(2)","stable")
        self.assertEqual(self.engine.starts,1)
    def test_unknown_outcome_never_replayed(self):
        self.engine.crash=True
        r=run_job(self.jobs,"print(1)","uncertain")
        self.assertEqual(r["code"],"host_outcome_unknown")
        self.assertEqual(run_job(self.jobs,"print(1)","uncertain")["state"],"running")
        self.assertEqual(self.engine.starts,1)
    def test_export_full_bytes_and_no_overwrite(self):
        r=run_job(self.jobs,"print(1)","export",{"outputs":[{"name":"data","max_bytes":20000}]})
        dest=self.root/"data.bin"
        out=export_output(self.jobs,r["job_id"],dest,"data")
        self.assertEqual(dest.read_bytes(),b"x"*20000)
        self.assertEqual(out["sha256"],digest(dest.read_bytes()))
        self.assertFalse(out["execution_started"])
        with self.assertRaises(FileExistsError):export_output(self.jobs,r["job_id"],dest,"data")
        self.assertEqual(self.engine.starts,1)
        self.assertEqual(list(self.root.glob(".lx-export-*")),[])
    def test_export_corruption_and_publication_race(self):
        r=run_job(self.jobs,"print(1)","bad-export",{"artifact":"binary","artifact_limit":20000})
        original=self.jobs.read_output
        dest=self.root/"bad.bin"
        def corrupt(*a,**kw):
            x=original(*a,**kw);x["base64"]=base64.b64encode(b"z"*x["length"]).decode("ascii");return x
        with patch.object(self.jobs,"read_output",side_effect=corrupt):
            with self.assertRaisesRegex(Rejected,"artifact_export_integrity"):
                export_output(self.jobs,r["job_id"],dest)
        self.assertFalse(dest.exists());self.assertEqual(list(self.root.glob(".lx-export-*")),[])
        def collision(*a,**kw):
            x=original(*a,**kw)
            if not dest.exists():dest.write_bytes(b"preserve")
            return x
        with patch.object(self.jobs,"read_output",side_effect=collision):
            with self.assertRaises(FileExistsError):export_output(self.jobs,r["job_id"],dest)
        self.assertEqual(dest.read_bytes(),b"preserve")
        self.assertEqual(list(self.root.glob(".lx-export-*")),[])
    def test_result_read_in_independent_process_without_runtime(self):
        r=run_job(self.jobs,"print(1)","process-read")
        script=Path(__file__).with_name("native_cli.py")
        env=dict(os.environ);env["PYTHONPATH"]=""
        call=subprocess.run([sys.executable,str(script),"--db",str(self.path),"result",r["job_id"]],
                            cwd=self.root,env=env,capture_output=True,text=True,timeout=10)
        self.assertEqual(call.returncode,0,call.stderr)
        self.assertEqual(json.loads(call.stdout),r)
    def test_command_errors_are_json_and_nonzero(self):
        missing=self.root/"missing.db";output=io.StringIO()
        with contextlib.redirect_stdout(output):status=main(["--db",str(missing),"status"])
        self.assertEqual(status,2);self.assertFalse(missing.exists())
        self.assertEqual(json.loads(output.getvalue())["state"],"rejected")
        spec=self.root/"duplicate.json";spec.write_text('{"x":1,"x":2}')
        output=io.StringIO()
        with contextlib.redirect_stdout(output):status=main(["--db",str(self.path),"workflow-plan",str(spec)])
        self.assertEqual(status,2);self.assertIn("duplicate",json.loads(output.getvalue())["detail"])
    def test_workflow_bounded_resume_complete_no_extra_start(self):
        spec=self.spec();path=self.root/"workflow.db";journal=Journal(path,spec)
        try:
            partial=run_workflow(self.jobs,journal,1)
            self.assertEqual(partial["state"],"paused");self.assertEqual(self.engine.starts,0)
        finally:journal.close()
        journal=Journal(path,spec)
        try:
            full=run_workflow(self.jobs,journal)
            self.assertEqual(full["state"],"completed");self.assertEqual(full["completed_stages"],2)
            self.assertEqual(self.engine.starts,2)
            again=run_workflow(self.jobs,journal)
            self.assertEqual(again["state"],"completed");self.assertEqual(again["action_count"],0)
            self.assertEqual(self.engine.starts,2)
        finally:journal.close()
        self.assertEqual({s["state"] for s in inspect_workflow(spec,path)["stages"]},{"completed"})
        missing=self.root/"absent-workflow.db"
        with self.assertRaises(sqlite3.OperationalError):inspect_workflow(spec,missing)
        self.assertFalse(missing.exists())
    def test_workflow_stops_on_failure_and_ambiguous_intent(self):
        spec=self.spec();spec["steps"]=[{"id":"a_fail","code":"print(1)"},{"id":"z_independent","code":"print(2)"}]
        self.engine.fail=True;journal=Journal(self.root/"failure.db",spec)
        try:
            r=run_workflow(self.jobs,journal)
            self.assertEqual(r["state"],"failed");self.assertEqual(self.engine.starts,1)
            self.assertEqual(run_workflow(self.jobs,journal)["action_count"],0)
        finally:journal.close()
        spec=self.spec();spec["workflow_id"]="unresolved"
        journal=Journal(self.root/"unknown.db",spec)
        try:
            journal.reserve()
            r=run_workflow(self.jobs,journal)
            self.assertEqual(r["state"],"held");self.assertEqual(r["reason"],"receipt_not_found")
            self.assertEqual(self.engine.starts,1)
            with self.assertRaises(ValueError):run_workflow(self.jobs,journal,65)
        finally:journal.close()
    def test_native_resource_schema_keeps_remote_plans_strict(self):
        spec=self.spec();resource={"dataset_id":"a"*64,"sha256":"a"*64,"format":"zip"}
        spec["steps"][0].update(dependencies=[resource],project={"dataset_id":"c"*64,"sha256":"c"*64,"format":"directory"},scratch_bytes=100)
        args=plan(spec,{})["stages"][0]["arguments"]
        self.assertEqual(args["inputs"]["dependencies"],[resource])
        self.assertEqual(args["inputs"]["scratch_bytes"],100)
        invalid=copy.deepcopy(spec);invalid.pop("execution_profile");invalid["origin"]="https://example.invalid/mcp"
        with self.assertRaisesRegex(ValueError,"native resources"):plan(invalid,{})
        invalid=copy.deepcopy(spec);invalid["steps"][0]["project"]["sha256"]="b"*64
        with self.assertRaisesRegex(ValueError,"bundle"):plan(invalid,{})

    def test_cancelled_stage_stops_workflow_without_attempt(self):
        spec=self.spec();journal=Journal(self.root/"cancel.db",spec)
        try:
            first=run_workflow(self.jobs,journal,1)
            rid=first["stages"][0]["request_id"]
            job=self.jobs.receipt(rid)["job_id"]
            result=self.jobs.cancel(job)
            self.assertFalse(result["execution_started"]);self.assertNotIn("attempt_id",result)
            stopped=run_workflow(self.jobs,journal)
            self.assertEqual(stopped["state"],"failed")
            self.assertEqual(self.engine.starts,0)
            self.assertEqual(self.jobs.stats()["receipt_count"],1)
        finally:journal.close()
    def test_lifecycle_cli_preserves_purged_idempotency(self):
        output=run_job(self.jobs,"print(1)","retired",{"artifact":"binary"})
        job=output["job_id"]
        self.jobs.purge(job)
        repeated=run_job(self.jobs,"print(1)","retired",{"artifact":"binary"})
        self.assertFalse(repeated["result_available"]);self.assertEqual(self.engine.starts,1)
        capture=io.StringIO()
        with contextlib.redirect_stdout(capture):status=main(["--db",str(self.path),"result",job])
        self.assertEqual(status,3);self.assertFalse(json.loads(capture.getvalue())["result_available"])
        capture=io.StringIO()
        with contextlib.redirect_stdout(capture):status=main(["--db",str(self.path),"gc"])
        self.assertEqual(status,0);self.assertGreater(json.loads(capture.getvalue())["reclaimed_logical_bytes"],0)
        self.assertEqual(self.jobs.stats()["retired_receipts"],1)
        with self.assertRaises(ValueError):export_output(self.jobs,job,self.root/"unavailable.bin")
        self.assertFalse((self.root/"unavailable.bin").exists())
    def test_pack_deterministic_tree_without_execution(self):
        from native_bundles import prepare_bundles
        source=self.root/"project";source.mkdir();(source/"pkg").mkdir()
        (source/"pkg"/"__init__.py").write_text("raise AssertionError('must never execute on host')\n")
        (source/"pkg"/"data.json").write_text('{"n":2}')
        for format in ("zip","directory"):
            dest=self.root/(format+".bin")
            result=pack_directory(source,dest,format)
            second=self.root/(format+"2.bin");pack_directory(source,second,format)
            self.assertEqual(dest.read_bytes(),second.read_bytes())
            ref={k:result[k] for k in ("dataset_id","sha256","format")}
            bundle=prepare_bundles([],ref,lambda _:dest.read_bytes())[0]
            self.assertEqual(bundle["file_count"],2)
            with self.assertRaises(FileExistsError):pack_directory(source,dest,format)
        (source/"link.py").symlink_to(source/"pkg"/"__init__.py")
        with self.assertRaisesRegex(ValueError,"symlink"):pack_directory(source,self.root/"bad.zip")
        self.assertFalse((self.root/"bad.zip").exists())
    def test_resource_manifest_is_verified_by_workflow(self):
        from native_bundles import pack_files
        raw=pack_files({"helper.py":b"VALUE = 3\n"});stored=self.jobs.put(raw)
        ref={"dataset_id":stored["dataset_id"],"sha256":stored["sha256"],"format":"zip"}
        spec=self.spec();spec["steps"][0]["dependencies"]=[ref]
        first=plan(spec,{})["stages"][0];args=first["arguments"]
        q=self.jobs.submit(args);result=self.jobs.continue_job(q["job_id"])
        receipt=self.jobs.receipt(first["request_id"])
        self.assertEqual(check_result(result,receipt,spec["steps"][0],args,spec["runtime_build"]),"completed")
        bad=copy.deepcopy(result);bad["execution_manifest"]["dependencies"][0]["mount"]="/wrong"
        self.assertEqual(check_result(bad,receipt,spec["steps"][0],args,spec["runtime_build"]),"mismatched")


    def test_pending_result_exit_and_journal_hardlink_rejected(self):
        args={"execution_profile":PROFILE,"origin":self.jobs.origin,"runtime_build":self.jobs.pinned_build,
              "request_id":"queued-cli","code":"print(1)","inputs":{}}
        job=self.jobs.submit(args)["job_id"]
        output=io.StringIO()
        with contextlib.redirect_stdout(output):status=main(["--db",str(self.path),"result",job])
        self.assertEqual(status,3);self.assertEqual(json.loads(output.getvalue())["state"],"queued")
        spec=self.root/"spec.json";spec.write_text(json.dumps(self.spec()))
        alias=self.root/"alias.db";os.link(self.path,alias)
        for journal in (self.path,alias):
            output=io.StringIO()
            with contextlib.redirect_stdout(output):status=main(["--db",str(self.path),"workflow-run",str(spec),"--journal",str(journal)])
            self.assertEqual(status,2);self.assertIn("different files",json.loads(output.getvalue())["detail"])
        self.assertIsNone(self.jobs.db.execute("SELECT name FROM sqlite_master WHERE name='workflow_meta'").fetchone())
        self.assertEqual(self.engine.starts,0)

if __name__=="__main__":unittest.main()
