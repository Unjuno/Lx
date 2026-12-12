import hashlib
import json
import unittest
from fleet import Ledger, fleet_validate

DIGEST = "a"*64
FINGERPRINT = "b"*64

def init_case(strict):
    ledger = Ledger(":memory:")
    spec = {"id": "one", "code": "print(1)"}
    if strict is not None:
        spec["require_complete_text"] = strict
    ledger.enqueue([spec])
    with ledger.tx():
        ledger.conn.execute("UPDATE fleet_jobs SET state='active',worker='L1',remote_id='one-remote',"
                            "attempt_id='first',build=?,fingerprint=? WHERE id='one'", (DIGEST, FINGERPRINT))
    row = ledger.conn.execute("SELECT * FROM fleet_jobs WHERE id='one'").fetchone()
    receipt = {
        "state": "succeeded", "stop_observed": True, "job_id": "one-remote", "attempt_id": "first",
        "execution_manifest": {"runtime_build": DIGEST, "request_fingerprint": FINGERPRINT,
                               "source_sha256": hashlib.sha256(spec["code"].encode()).hexdigest()},
        "result": {"exit_code": 0, "termination": None, "stdout": "あ", "stderr": "",
                   "stdout_truncated": False, "stderr_truncated": False, 
                   "stdout_captured_bytes": 3, "stdout_total_bytes": 3,
                   "stderr_captured_bytes": 0, "stderr_total_bytes": 0},
    }
    return ledger, row, receipt

class TextPolicyTest(unittest.TestCase):
    def test_strict_admits_complete_and_archives(self):
        ledger, row, receipt = init_case(True)
        self.assertEqual(ledger.collect(row, receipt), "collected")
        self.assertEqual(ledger.status()[0]["state"], "succeeded")
        self.assertEqual(json.loads(ledger.status()[0]["result"]), receipt)

    def test_strict_archives_terminal_local_failure_without_replay(self):
        ledger, row, receipt = init_case(True)
        receipt["result"].update(stdout="あ"*1333+"\ufffd", stdout_truncated=True,
                                 stdout_captured_bytes=4000, stdout_total_bytes=4002)
        self.assertEqual(ledger.collect(row, receipt), "collected_incomplete_output")
        rec = ledger.status()[0]
        self.assertEqual(rec["state"], "failed")
        self.assertEqual(rec["reason"], "incomplete_text_output")
        self.assertEqual(json.loads(rec["result"]), receipt)
        self.assertEqual(rec["result_sha"], hashlib.sha256(rec["result"].encode()).hexdigest())
        ledger.enqueue([json.loads(row["spec"])])
        self.assertEqual(ledger.status()[0]["state"], "failed")
        self.assertEqual(ledger.status()[0]["remote_id"], "one-remote")
        self.assertIsNone(ledger.claim("L1", {"url":"https://l1.example.chatgpt.site/mcp","build":DIGEST}, {})[0])

    def test_validates_flag_type(self):
        with self.assertRaises(ValueError):
            fleet_validate({"id":"one","code":"print(1)","require_complete_text":1})

    def test_missing_flag_metadata_is_failure_only_in_strict_mode(self):
        for strict in (None, False, True):
            ledger, row, receipt = init_case(strict)
            del receipt["result"]["stdout_truncated"]
            ledger.collect(row, receipt)
            self.assertEqual(ledger.status()[0]["state"], "failed" if strict else "succeeded")

    def test_strict_preserves_genuine_remote_failure(self):
        ledger, row, receipt = init_case(True)
        receipt["state"]="failed"
        receipt["result"].update(exit_code=124,termination="fuel_exhausted")
        self.assertEqual(ledger.collect(row, receipt), "collected")
        self.assertIsNone(ledger.status()[0]["reason"])

    def test_fingerprint_still_required(self):
        ledger, row, receipt = init_case(True)
        receipt["execution_manifest"]["request_fingerprint"]="c"*64
        self.assertEqual(ledger.collect(row, receipt), "held_for_result")
        self.assertIsNone(ledger.status()[0]["result"])

if __name__=="__main__":
    unittest.main()
