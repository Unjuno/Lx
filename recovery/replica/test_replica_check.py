from copy import deepcopy
import unittest
from replica_check import check

BUILD="a"*64
SOURCE="b"*64

def sample(site):
    cap={"site":site,"runtime_build":BUILD,"indexed_transfer":{"limit_bytes":268435456}}
    result={"state":"succeeded","stop_observed":True,
            "execution_manifest":{"runtime_build":BUILD,"source_sha256":SOURCE},
            "result":{"exit_code":0,"stdout":"a"*3999+"b","stderr":"c"*1999+"d",
            "stdout_total_bytes":4001,"stdout_captured_bytes":4000,"stdout_truncated":True,
            "stderr_total_bytes":2001,"stderr_captured_bytes":2000,"stderr_truncated":True}}
    return {"capabilities":cap,"probe":result}

class ReplicaTests(unittest.TestCase):
    def test_site_label_is_not_runtime_identity(self):
        self.assertEqual(check(sample("L1"),sample("L7"),SOURCE),[])
    def test_config_and_capture_drift_are_distinct(self):
        l7=sample("L7")
        l7["capabilities"]["indexed_transfer"]["limit_bytes"]=67108864
        del l7["probe"]["result"]["stdout_truncated"]
        self.assertIn("capabilities.indexed_transfer.limit_bytes",check(sample("L1"),l7,SOURCE))
        self.assertIn("replica.probe.result.stdout_truncated",check(sample("L1"),l7,SOURCE))
    def test_completed_but_wrong_source_is_not_accepted(self):
        l7=sample("L7")
        l7["probe"]["execution_manifest"]["source_sha256"]="0"*64
        self.assertIn("replica.probe.execution_manifest.source_sha256",check(sample("L1"),l7,SOURCE))
    def test_both_must_report_truncation_and_stop(self):
        l1,l7=sample("L1"),sample("L7")
        l1["probe"]["result"]["stderr_truncated"]=False
        l7["probe"]["stop_observed"]=False
        findings=check(l1,l7,SOURCE)
        self.assertIn("reference.probe.result.stderr_truncated",findings)
        self.assertIn("replica.probe.stop_observed",findings)

if __name__=="__main__":
    unittest.main()
