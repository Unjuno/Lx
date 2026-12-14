"""Analysis variant: lock, identity and ledger contracts."""
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from linux_cpu import Ledger,PROFILE,digest
from linux_cpu_analysis import AnalysisLedger,VARIANT,pins
from linux_cpu_science import pins as science_pins
from linux_cpu_engineering import pins as engineering_pins

class AnalysisTests(unittest.TestCase):
    def test_lock_and_shared_versions(self):
        boot,rows=pins()
        self.assertEqual(len(rows),20)
        old={r["name"].lower():r for r in science_pins()[1]+engineering_pins()[1]}
        for r in rows:
            if r["name"].lower() in old:self.assertEqual(r,old[r["name"].lower()])
        versions={r["name"].lower():r["version"] for r in rows}
        self.assertEqual(versions["shap"],"0.47.2")
        self.assertEqual(versions["umap-learn"],"0.5.7")
        self.assertEqual(versions["hdbscan"],"0.8.40")
        self.assertEqual(versions["numba"],"0.61.2")
        self.assertNotIn("torch",versions)
    def test_changed_shared_pin_rejected(self):
        _,rows=pins()
        changed=copy.deepcopy(rows)
        next(r for r in changed if r["name"]=="numpy")["sha256"]="0"*64
        with patch("linux_cpu_analysis.load_json",return_value=changed):
            with self.assertRaisesRegex(ValueError,"shared analysis wheel changed"):pins()
    def test_ledger_identity_and_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);path=root/"jobs.db"
            with patch("linux_cpu_analysis.identity",return_value=("a"*64,{"variant":VARIANT})):
                j=AnalysisLedger(root,path,create=True)
                try:
                    src=root/"source.py";src.write_text("lx_emit('answer',b'42')\n")
                    req={"execution_profile":PROFILE,"origin":j.origin,"runtime_build":j.build,
                         "request_id":"test","source":src.name,"source_sha256":digest(src.read_bytes()),
                         "inputs":[],"outputs":[{"name":"answer","max_bytes":16}]}
                    response={"exit_code":0,"stdout":"","stderr":"","stdout_truncated":False,
                              "stderr_truncated":False,"call_elapsed_s":.1,"error":None,"outputs":{"answer":b"42"}}
                    with patch("linux_cpu.execute",side_effect=lambda *a:copy.deepcopy(response)) as execute:
                        r=j.run(req,root);self.assertEqual(j.run(req,root),r);self.assertEqual(execute.call_count,1)
                    self.assertEqual(r["state"],"succeeded")
                finally:j.close()
            j=Ledger(None,path,read_only=True)
            try:j.export(r["job_id"],"answer",root/"out")
            finally:j.close()
            self.assertEqual((root/"out").read_bytes(),b"42")
            with patch("linux_cpu_analysis.identity",return_value=("b"*64,{})):
                with self.assertRaisesRegex(ValueError,"build changed"):AnalysisLedger(root,path)
    def test_common_coordinator_registry_and_review(self):
        import lx_local as local
        import lx_cpu_release as release
        from linux_cpu_portable import prepare_plan,SCOPE
        self.assertIs(release.CLASSES[VARIANT],AnalysisLedger)
        build=local.BUILDS[VARIANT][0]
        target={"profile":PROFILE,"variant":VARIANT,"runtime_build":build}
        self.assertEqual(set(local.operation_evidence(target)),{"shap.TreeExplainer","umap.UMAP","hdbscan.HDBSCAN"})
        t={**target,"id":"analysis","origin":"local-linux:"+"1"*32,"scope":SCOPE}
        req={"schema":"lx.portable_job/v1","request_id":"analysis-test","code":"lx_emit('answer',b'42')",
             "requirements":[{"operation":"shap.TreeExplainer"}],"inputs":[],"outputs":[{"name":"answer","max_bytes":16}],
             "minimum_guest_memory_bytes":0,"scratch_bytes":0,"allowed_targets":["analysis"]}
        plan,source=prepare_plan(req,t)
        self.assertEqual(plan["target"]["variant"],VARIANT)
        self.assertIn(plan["review_sha256"].encode(),source)
    def test_private_ledger_no_replacement(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"jobs.db"
            with patch("linux_cpu_analysis.identity",return_value=("a"*64,{})):
                j=AnalysisLedger(tmp,path,create=True);j.close()
                self.assertEqual(path.stat().st_mode&0o777,0o600)
                with self.assertRaises(FileExistsError):AnalysisLedger(tmp,path,create=True)

if __name__=="__main__":unittest.main()
