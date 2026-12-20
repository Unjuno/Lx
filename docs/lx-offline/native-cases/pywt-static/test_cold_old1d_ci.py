import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import cold_old1d_ci as ci


class CapTests(unittest.TestCase):
    def test_archive_reader_is_failclosed_without_crossing_allowance(self):
        body = io.BytesIO(b"abc!" * 4)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "data"
            with self.assertRaisesRegex(ValueError, "archive budget"):
                ci.copy_pinned(body, out, "0" * 64, 7, None)
            self.assertEqual(body.tell(), 7)
            self.assertFalse(out.exists())

    def test_size_and_sha_and_exclusive_destination(self):
        data = b"a fixed archive"
        digest = hashlib.sha256(data).hexdigest()
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "data"
            self.assertEqual(ci.copy_pinned(io.BytesIO(data), out, digest, 100, len(data)), len(data))
            self.assertEqual(out.read_bytes(), data)
            with self.assertRaises(FileExistsError):
                ci.copy_pinned(io.BytesIO(b"replacement"), out, digest, 100, None)
            self.assertEqual(out.read_bytes(), data)

    def test_unapproved_host_and_refusal_on_wrong_baseline(self):
        for url in ["http://github.com/", "https://github.com@invalid.example/", "https://github.com:123/a"]:
            self.assertFalse(ci.allowed(url))
        self.assertTrue(ci.allowed("https://codeload.github.com/a/b/legacy.tar.gz/123"))
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "highs-metered.wasm"
            out.write_bytes(b"not the original byte-pinned runtime")
            with self.assertRaisesRegex(ValueError, "baseline runtime"):
                ci.verify_reference(Path(d))

    def test_deadline_reuses_unused_time_but_preserves_the_reserve(self):
        with patch("time.monotonic", return_value=100.0):
            self.assertEqual(ci.budget(2400.0, ci.BASELINE_RESERVE + ci.PYWT_RESERVE), 1520)
            with self.assertRaisesRegex(ValueError, "reserve"):
                ci.budget(880.0, ci.BASELINE_RESERVE + ci.PYWT_RESERVE)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, "before launch"):
                ci.phase("gate", ["/cannot-be-launched"], Path(d), {}, 0, 0)

    def test_pinned_uv_is_inside_the_same_budget(self):
        self.assertTrue(ci.allowed(ci.UV_PIN["url"]))
        self.assertEqual(ci.SIZES[ci.UV_NAME], 18_220_893)
        self.assertEqual(len(ci.SIZES) + len(ci.UNKNOWN_SIZE), 21)
        self.assertEqual(ci.TRANSFER - sum(ci.SIZES.values()), 22_862_096)

    def test_full_fetch_inventory_against_the_checked_in_public_lock(self):
        # The production code and this test both read the checkout's actual
        # historical lock. Do not create a test lock from SIZES or public_inputs.
        published = json.loads((ci.HIGH / "public-downloads.json").read_bytes())["archives"]
        names = set(published) | {
            "wasiverse-upstream-commit.tgz",
            "pywavelets-1.8.0.tar.gz",
            "uv-0.13.15-py3-none-manylinux2014_x86_64.manylinux_2_17_x86_64.whl",
        }
        with patch.object(ci, "build_opener", side_effect=AssertionError("inventory must not open the network")):
            inventory = ci.public_inputs()
        self.assertEqual(len(published), 18)
        self.assertEqual(len(inventory), 21)
        self.assertEqual(set(inventory), names)
        self.assertEqual({name: inventory[name] for name in published}, published)
        self.assertEqual(ci.SIZES.keys() | ci.UNKNOWN_SIZE, names)
        self.assertEqual(ci.UNKNOWN_SIZE, {"qhull-8.0.2.tar.gz", "wasiverse-upstream-commit.tgz"})
        self.assertEqual(ci.TRANSFER - sum(ci.SIZES.values()), 22_862_096)

        # Independent specific regression: official PyPI wheel metadata and
        # the observed #202 job 155878530148 give this particular size and hash.
        ninja = "ninja-1.13.2-py3-none-manylinux2014_x86_64.manylinux_2_17_x86_64.whl"
        self.assertEqual(published[ninja]["sha256"],
                         "65a24341b5ac09fcadcc37082660be40a94174e51a937fabf6e2cae26225fa2c")
        self.assertEqual(ci.SIZES[ninja], 183_365)

    def test_exact_historical_recovery_is_present(self):
        source = ci.HERE / "historical_recover_v38.py"
        self.assertTrue(source.is_file(), "the exact #8 recovery source is not vendored")
        self.assertEqual(source.stat().st_size, 6166)
        self.assertEqual(ci.digest(source),
                         "24b41bd4c2c6a1295e109661ce453a14e600e663f4b755bc7dd992694d965446")

    def test_checked_recovery_copy_input_refuses_changed_or_linked_file(self):
        self.assertTrue(hasattr(ci, "checked_recovery_bytes"), "pre-fetch recovery input guard is missing")
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            p = root / "part-fixed"
            data = b"real bytes"
            expected = hashlib.sha256(data).hexdigest()
            p.write_bytes(data)
            self.assertEqual(ci.checked_recovery_bytes(p, root, len(data), expected), data)
            p.write_bytes(b"bad! bytes")
            with self.assertRaisesRegex(ValueError, "public recovery input"):
                ci.checked_recovery_bytes(p, root, len(data), expected)
            link = root / "link"
            link.symlink_to(p)
            with self.assertRaisesRegex(ValueError, "public recovery input"):
                ci.checked_recovery_bytes(link, root, len(data), expected)

    def test_one_attempt(self):
        valid = {"GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": "Unjuno/Lx",
                 "GITHUB_EVENT_NAME": "pull_request", "GITHUB_RUN_ATTEMPT": "1",
                 "RUNNER_ENVIRONMENT": "github-hosted"}
        self.assertTrue(ci.approved_environment(valid))
        for name in valid:
            self.assertFalse(ci.approved_environment({**valid, name: "wrong"}))


if __name__ == "__main__":
    unittest.main()
