"""Read-only tests for the fixed LX Linux profiles and host preflight."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "recovery"))
import check_linux_cpu_host as host


def digest(x):
    return hashlib.sha256(host.canonical(x)).hexdigest()


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref = host.reference(ROOT)

    def test_recorded_jobs_not_fresh_runs(self):
        jobs, attempts = set(), set()
        totals = [0, 0, 0]
        for variant, (fname, _) in host.LOGS.items():
            rows = [json.loads(line) for line in
                    (ROOT / "recovery" / "linux-cpu" / fname).read_bytes().splitlines()]
            env, summary = self.ref[variant], rows[-1]
            self.assertEqual(summary["cases"], len(rows) - 2)
            self.assertEqual(summary["recorded_jobs"], summary["cases"])
            for k in ["failures", "hosted_calls", "repeat_extra_jobs"]:
                self.assertEqual(summary[k], 0)
            for row in rows[1:-1]:
                name, r = row["name"], row["result"]
                b, m = r["result"], r["manifest"]
                self.assertEqual(r["request_id"], name)
                self.assertEqual(m["request_id"], name)
                for k in ["origin", "runtime_build"]:
                    self.assertEqual(r[k], env[k])
                    self.assertEqual(m[k], env[k])
                self.assertEqual(r["result_sha256"], digest(b))
                self.assertEqual(r["request_fingerprint"], digest(m))
                self.assertIs(row["pass"], True)
                self.assertIs(r["stop_observed"], True)
                self.assertIs(r["automatic_replay"], False)
                self.assertIs(b["stdout_truncated"], False)
                self.assertIs(b["stderr_truncated"], False)
                self.assertTrue(0 <= b["call_elapsed_s"] < 90)
                self.assertNotIn(r["job_id"], jobs)
                self.assertNotIn(r["attempt_id"], attempts)
                jobs.add(r["job_id"])
                attempts.add(r["attempt_id"])
                if name == "expected-failure":
                    self.assertEqual(r["state"], "failed")
                    self.assertNotEqual(b["exit_code"], 0)
                    self.assertIn("fixed expected failure", b["stderr"])
                    totals[1] += 1
                else:
                    self.assertEqual(r["state"], "succeeded")
                    self.assertIsNone(b["error"])
                    self.assertEqual(b["exit_code"], 0)
                    self.assertCountEqual([x["name"] for x in b["binary_outputs"]],
                                          [x["name"] for x in m["outputs"]])
                    totals[0] += 1
                if "metrics" in row:
                    output, = [x for x in b["binary_outputs"] if x["name"] == "metrics"]
                    self.assertEqual(output["sha256"], digest(row["metrics"]))
                    self.assertEqual(output["bytes"], len(host.canonical(row["metrics"])))
                    totals[2] += 1
        self.assertEqual(totals, [40, 1, 15])

    def test_reject_changed_lock_or_record_or_adapter(self):
        original = host.read
        for name in ("analysis-lock.json", "verification.jsonl", "linux_cpu_analysis.py"):
            def modified(path):
                data = original(path)
                return data.replace(b"0", b"1", 1) if path.name == name else data
            with self.subTest(name=name), patch.object(host, "read", modified):
                with self.assertRaises(ValueError):
                    host.reference(ROOT)

    def test_no_runtime_or_subprocess_by_default(self):
        with patch.object(subprocess, "run") as run:
            out = host.inspect(ROOT, {})
            run.assert_not_called()
        self.assertEqual(out["status"], "BLOCKED_OR_INCOMPLETE")
        self.assertFalse(out["deployment_verified"])
        self.assertFalse(out["unreviewed_source_allowed"])
        self.assertFalse(out["aggregate_rss_certified"])
        self.assertEqual(out["new_scientific_runs"], 0)
        self.assertEqual([r["pinned_packages"] for r in out["profiles"].values()], [51,85,45,20])
        self.assertTrue(all(r["installed_tree"] == "NOT_CHECKED" for r in out["profiles"].values()))

    def test_missing_home_does_not_start_compute(self):
        out = host.inspect(ROOT, {"analysis-v1": ROOT / "recovery" / "nonexistent-analysis-home"})
        self.assertEqual(out["profiles"]["analysis-v1"]["installed_tree"], "MISMATCH")
        self.assertEqual(out["new_scientific_runs"], 0)

    def test_file_identity_and_symlink_refusal(self):
        pkg = Path("/not-a-real-lx-home")
        rows = [{"path": "p", "bytes": 1, "sha256": host.sha(b"a")}]
        meta = {"files": 1, "bytes": 1, "tree_sha256": digest(rows)}
        def inspect_file(mode, raw):
            def lstat(p):
                return SimpleNamespace(st_mode=mode if p.name == "p" else stat.S_IFDIR | 0o700,
                                       st_uid=os.getuid(), st_size=1)
            with (patch.object(Path, "lstat", lstat), patch.object(host, "read", return_value=host.canonical(meta)),
                  patch.object(host.os, "walk", return_value=[(pkg / "packages", [], ["p"])]),
                  patch.object(host, "file_sha", return_value=host.sha(raw))):
                return host.check_home(pkg, meta)
        inspect_file(stat.S_IFREG, b"a")
        with self.assertRaises(ValueError):
            inspect_file(stat.S_IFREG, b"b")
        with self.assertRaises(ValueError):
            inspect_file(stat.S_IFLNK, b"a")

    def test_namespace_denied_no_retry(self):
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess(
                [], 1, b"", b"denied")) as run:
            result = host.namespace()
            run.assert_called_once()
            cmd = run.call_args.args[0]
            self.assertEqual(cmd[0], "/usr/bin/prlimit")
            for flag in ("--disable-userns", "--unshare-all", "--clearenv", "--cap-drop",
                         "--cpu=60:62", "--as=4294967296:4294967296", "--core=0:0"):
                self.assertIn(flag, cmd)
            self.assertEqual(cmd[-6:-1], ["/usr/bin/python3.12", "-I", "-S", "-B", "-c"])
            self.assertFalse(result["ok"])

    def test_mismatched_tools_skip_isolation_probe(self):
        with (patch.object(host, "file_sha", return_value="0"*64),
              patch.object(subprocess, "run") as run):
            out = host.inspect(ROOT, {}, True)
            run.assert_not_called()
            self.assertEqual(out["probes"], {})
            self.assertIn("isolation probe skipped: host prerequisites differ", out["reasons"])
            self.assertEqual(out["status"], "BLOCKED_OR_INCOMPLETE")

    def test_timeout_no_retry(self):
        with patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("probe", 10)) as run:
            result = host.namespace()
            run.assert_called_once()
        self.assertFalse(result["ok"])

    def test_wrong_guest_version(self):
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess(
                [], 0, b"cpython 3 13 5\n", b"")):
            self.assertFalse(host.namespace()["ok"])

    def test_matched_prerequisites_are_not_execution_or_certification(self):
        h = self.ref["base"]["capabilities"]
        expected = h["installation"]["host"]
        with (patch.object(host, "reference", return_value=self.ref),
              patch.object(host.platform, "machine", return_value=expected["machine"]),
              patch.object(host.platform, "libc_ver", return_value=expected["libc"]),
              patch.object(host.platform, "python_version", return_value=expected["python"]),
              patch.object(host.platform, "system", return_value="Linux"),
              patch.object(host, "file_sha", side_effect=lambda p: h["host_binaries"][str(p)]),
              patch.object(Path, "is_file", return_value=True),
              patch.object(Path, "is_dir", return_value=True),
              patch.object(host.os, "access", return_value=True),
              patch.object(host, "check_home") as check,
              patch.object(host, "namespace", return_value={"ok": True}) as probe):
            out = host.inspect(ROOT, {k: ROOT / k for k in host.LOGS}, True)
            self.assertEqual(check.call_count, 4)
            self.assertEqual(probe.call_count, 1)
            self.assertEqual(out["status"], "MATCHED_PREREQUISITES_ONLY")
            self.assertFalse(out["deployment_verified"])
            self.assertEqual(out["new_scientific_runs"], 0)


if __name__ == "__main__":
    unittest.main()
