import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from fleet import Ledger
from verify_text_result import receipt
from export_result import checked_result


class ExportResult(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name)/"test # %.sqlite"
        self.ledger = Ledger(self.db)
        self.addCleanup(self.ledger.conn.close)
        self.ledger.enqueue([{"id":"x","code":"print(42)"}])
        row = self.ledger.conn.execute("SELECT code_sha FROM fleet_jobs WHERE id='x'").fetchone()
        self.raw = receipt("雪\n","警告")
        self.raw.update(job_id="remote-x",attempt_id="one",execution_manifest={
            "source_sha256":row["code_sha"],"runtime_build":"a"*64,"request_fingerprint":"b"*64})
        # Use production collection to obtain the saved bytes.
        with self.ledger.tx():
            self.ledger.conn.execute("UPDATE fleet_jobs SET state='active',worker='L1',remote_id='remote-x',attempt_id='one',build=?,fingerprint=? WHERE id='x'",("a"*64,"b"*64))
        row = self.ledger.conn.execute("SELECT * FROM fleet_jobs WHERE id='x'").fetchone()
        self.assertEqual(self.ledger.collect(row,self.raw),"collected")

    def update(self, **columns):
        sql = ", ".join(f"{k}=?" for k in columns)
        with self.ledger.tx():
            self.ledger.conn.execute("UPDATE fleet_jobs SET "+sql+" WHERE id='x'", tuple(columns.values()))

    def replace_receipt(self, draft):
        b = json.dumps(draft,ensure_ascii=False)
        self.update(result=b,result_sha=hashlib.sha256(b.encode("utf-8")).hexdigest())

    def test_exact_payload_and_no_db_changes(self):
        before = self.db.read_bytes()
        self.assertEqual(checked_result(self.db,"x","stdout"),"雪\n".encode())
        self.assertEqual(checked_result(self.db,"x","stderr"),"警告".encode())
        stored = self.ledger.conn.execute("SELECT result FROM fleet_jobs").fetchone()[0]
        self.assertEqual(checked_result(self.db,"x","receipt"),stored.encode())
        self.assertEqual(before,self.db.read_bytes())

    def test_corrupted_bytes_rejected(self):
        self.update(result="{}")
        with self.assertRaisesRegex(ValueError,"digest"):
            checked_result(self.db,"x","stdout")

    def test_locally_failed_rejected(self):
        self.update(state="failed")
        with self.assertRaisesRegex(ValueError,"successful"):
            checked_result(self.db,"x","stdout")

    def test_incomplete_remote_output_rejected_even_with_matching_digest(self):
        self.raw["result"]["stdout_truncated"] = True
        self.replace_receipt(self.raw)
        with self.assertRaisesRegex(ValueError,"truncated"):
            checked_result(self.db,"x","stdout")

    def test_wrong_identity_rejected_even_with_matching_digest(self):
        self.raw["attempt_id"] = "other"
        self.replace_receipt(self.raw)
        with self.assertRaisesRegex(ValueError,"identity"):
            checked_result(self.db,"x","stdout")

    def test_absent_row_and_database(self):
        with self.assertRaisesRegex(ValueError,"not found"):
            checked_result(self.db,"missing","stdout")
        missing = self.db.with_name("missing.sqlite")
        with self.assertRaisesRegex(ValueError,"database"):
            checked_result(missing,"x","stdout")
        self.assertFalse(missing.exists())

    def test_cli_failure_has_no_stdout(self):
        self.update(result_sha=None)
        script = Path(__file__).with_name("export_result.py")
        out = subprocess.run([sys.executable,str(script),"--db",str(self.db),"x"],capture_output=True)
        self.assertEqual(out.returncode,2)
        self.assertEqual(out.stdout,b"")
        self.assertIn(b"digest",out.stderr)


if __name__ == "__main__":
    unittest.main()
