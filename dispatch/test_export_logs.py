import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import tempfile
import unittest
from unittest.mock import patch

from export_logs import ExportError, export_logs

SECRET = "PRIVATE-CANARY-8193"


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db, self.output = self.root / "local.sqlite", self.root / "handoff.jsonl"
        with sqlite3.connect(self.db) as db:
            db.execute("""CREATE TABLE fleet_jobs (
                id, spec, request_id, code_sha, worker, origin, build, state,
                remote_id, attempt_id, fingerprint, result, result_sha, reason
            )""")

    def insert(self, state="succeeded", result=True, reason=SECRET, flags=None,
               bad_sha=False, bad_binding=False, worker="l1", big=False):
        body = dict(state=state, job_id=SECRET, attempt_id=SECRET, stop_observed=True,
                    result=dict(stdout=SECRET, stderr=SECRET, traceback=SECRET), error=SECRET,
                    execution_manifest=dict(source_sha256="a"*64,
                                            request_fingerprint="b"*64,
                                            runtime_build=SECRET))
        if flags:
            body["result"].update(flags)
        if bad_binding:
            body["attempt_id"] = "another-attempt"
        if big:
            body["result"]["stdout"] = "水"*200000
        raw = json.dumps(body, ensure_ascii=False) if result else None
        digest = hashlib.sha256(raw.encode()).hexdigest() if result else None
        with sqlite3.connect(self.db) as db:
            db.execute("INSERT INTO fleet_jobs VALUES (" + ",".join("?"*14) + ")", (
                SECRET, SECRET, SECRET, "a"*64, worker, SECRET, SECRET, state,
                SECRET, SECRET, "b"*64, raw, "f"*64 if bad_sha else digest, reason))

    def read(self):
        raw = self.output.read_bytes().splitlines(keepends=True)
        records = list(map(json.loads, raw))
        self.assertEqual(len(records)-1, records[-1]["rows"])
        self.assertEqual(hashlib.sha256(b"".join(raw[:-1])).hexdigest(),
                         records[-1]["records_sha256"])
        return records[:-1]

    def test_allowlist_and_private_mode(self):
        self.insert()
        self.assertEqual(export_logs(self.db, self.output), 1)
        row, = self.read()
        self.assertEqual(set(row), {"schema_version", "type", "run_ref", "worker_label",
                                     "state", "result_availability", "stop_observed",
                                     "output_completeness", "diagnostic_code"})
        self.assertNotIn(SECRET.encode(), self.output.read_bytes())
        self.assertEqual(stat.S_IMODE(self.output.stat().st_mode), 0o600)
        self.assertEqual(row["worker_label"], "L1")
        self.assertEqual(row["result_availability"], "available_verified")
        self.assertEqual(row["output_completeness"], "unknown")

    def test_ambiguity_and_integrity(self):
        self.insert(state="queued", result=False, worker=SECRET)
        self.insert(state="active", result=False, reason="result_not_retained")
        self.insert(state="active", result=False, reason="missing_or_mismatched_result")
        self.insert(bad_sha=True)
        self.insert(bad_binding=True)
        self.insert(big=True)
        self.insert(flags={"stdout_truncated": True})
        self.insert(flags={"stdout_truncated": False, "stderr_truncated": False})
        export_logs(self.db, self.output)
        runs = self.read()
        self.assertEqual([r["result_availability"] for r in runs],
                         ["pending", "not_retained", "missing", "integrity_failed",
                          "integrity_failed", "not_checked_size_limit",
                          "available_verified", "available_verified"])
        self.assertEqual([r["output_completeness"] for r in runs[-2:]], ["truncated", "complete"])
        self.assertIsNone(runs[0]["worker_label"])
        self.assertTrue(all(r["stop_observed"] is None for r in runs[:-2]))

    def test_refuses_overwrite_and_symlink(self):
        original = self.root / "original"
        original.write_text("original")
        for symlink in (False, True):
            with self.subTest(symlink=symlink):
                if symlink:
                    self.output.symlink_to(original)
                else:
                    self.output.write_text("original")
                with self.assertRaises(FileExistsError):
                    export_logs(self.db, self.output)
                self.assertEqual(self.output.read_text(), "original")
                self.assertEqual(list(self.root.glob(".lx-export-*")), [])
                self.output.unlink()

    def test_aborts_without_partial_publish(self):
        self.insert()
        with patch("export_logs.MAX_ROWS", 0), self.assertRaises(ExportError):
            export_logs(self.db, self.output)
        self.assertFalse(self.output.exists())
        self.assertEqual(list(self.root.glob(".lx-export-*")), [])

    def test_empty_ledger(self):
        source_before = self.db.read_bytes()
        self.assertEqual(export_logs(self.db, self.output), 0)
        self.assertEqual(self.read(), [])
        self.assertEqual(self.db.read_bytes(), source_before)

    def test_rejects_view_and_no_create_for_missing_input(self):
        with sqlite3.connect(self.db) as db:
            db.execute("DROP TABLE fleet_jobs")
            db.execute("CREATE VIEW fleet_jobs AS SELECT 1")
        with self.assertRaises(ExportError):
            export_logs(self.db, self.output)
        missing = self.root / "missing.sqlite"
        with self.assertRaises(FileNotFoundError):
            export_logs(missing, self.output)
        self.assertFalse(missing.exists())
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
