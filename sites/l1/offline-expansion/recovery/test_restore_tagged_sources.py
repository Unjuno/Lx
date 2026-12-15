"""Fresh Git-object recovery for independent pinned packages; local fixture transfers only."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


class RestoreTagged(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.mirrors = self.root / "mirrors"
        self.mirrors.mkdir()
        self.lock = self.root / "lock.json"
        self.dest = self.root / "restored"

    def source(self, name):
        d = self.mirrors / name
        d.mkdir()
        git(d, "init", "-q")
        git(d, "config", "user.email", "fixture@example.invalid")
        git(d, "config", "user.name", "Offline fixture")
        (d / "fixture.txt").write_text("no candidate code executed\n")
        git(d, "add", "fixture.txt")
        git(d, "commit", "-q", "-m", "synthetic input")
        git(d, "tag", "-a", "v1.0", "-m", "one exact synthetic tag")
        return {"name": name, "tag": "v1.0", "commit": git(d, "rev-parse", "HEAD"),
                "upstream": "https://github.com/example/" + name}

    def invoke(self, specs, expected):
        self.lock.write_text(specs if isinstance(specs, str) else json.dumps({"packages": specs}))
        rec = subprocess.run([sys.executable, "-I", "-S", "-B",
                              str(HERE / "restore_tagged_sources.py"),
                              "--lock", str(self.lock), "--output", str(self.dest),
                              "--local-cache", str(self.mirrors)],
                             capture_output=True, text=True)
        self.assertEqual(rec.returncode, expected, rec.stderr)
        return json.loads(rec.stdout) if rec.stdout else None

    def test_mismatch_missing_and_success_are_isolated(self):
        a, b, c = [self.source(s) for s in ("alpha", "beta", "zeta")]
        a["tag"] = "missing"
        b["commit"] = "0" * 40
        j = self.invoke([a, b, c], 2)
        outcomes = [(r["name"], r["status"], r.get("reason")) for r in j["packages"]]
        self.assertEqual(outcomes, [
            ("alpha", "not_recovered", "tag_fetch_failed"),
            ("beta", "not_recovered", "tag_commit_mismatch"),
            ("zeta", "git_objects_verified", None),
        ])
        self.assertEqual(j["source_preparation"], "not_performed")
        self.assertEqual([p.name for p in self.dest.iterdir()], ["zeta"])
        self.assertEqual(git(self.dest / "zeta", "rev-parse", "HEAD"), c["commit"])
        self.assertEqual(git(self.dest / "zeta", "rev-parse", "--is-bare-repository"), "true")
        self.assertFalse((self.dest / "zeta/fixture.txt").exists())
        self.assertEqual(git(self.dest / "zeta", "show", "HEAD:fixture.txt"), "no candidate code executed")

    def test_explicit_missing_cache_is_not_network_fallback(self):
        lock = {"name": "absent", "tag": "v1.0", "commit": "0" * 40,
                "upstream": "https://github.com/example/absent"}
        j = self.invoke([lock], 2)
        self.assertEqual(j["packages"][0]["reason"], "local_cache_missing")
        self.assertFalse(any(self.dest.iterdir()))

    def test_malformed_origin_does_not_block_unrelated_candidate(self):
        bad, good = self.source("alpha"), self.source("zeta")
        bad["upstream"] = "https://github.com/example/alpha?query=1"
        j = self.invoke([bad, good], 2)
        self.assertEqual(j["packages"][0]["reason"], "invalid_origin_or_pin")
        self.assertTrue((self.dest / "zeta").is_dir())

    def test_registry_duplicate_key_and_existing_output_are_rejected(self):
        item = self.source("alpha")
        self.assertIsNone(self.invoke('{"packages":[],"packages":' + json.dumps([item]) + '}', 2))
        self.assertFalse(self.dest.exists())
        self.dest.mkdir()
        (self.dest / "marker").write_bytes(b"retain")
        self.assertIsNone(self.invoke([item], 2))
        self.assertEqual((self.dest / "marker").read_bytes(), b"retain")


if __name__ == "__main__":
    unittest.main()
