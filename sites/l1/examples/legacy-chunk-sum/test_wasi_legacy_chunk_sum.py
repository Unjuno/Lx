"""Acceptance of the old Dask fixture's exact, bounded calculation, not its API."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ENTRY = Path(__file__).with_name("wasi_legacy_chunk_sum.py")


class LegacyChunkSum(unittest.TestCase):
    def setUp(self):
        self.assertTrue(ENTRY.is_file(), "legacy chunk calculation not yet implemented")
        spec = importlib.util.spec_from_file_location("legacy_chunk_sum", ENTRY)
        self.calc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.calc)

    def test_process_every_value_in_the_original_partitioning(self):
        rows = [self.calc.make_chunk(i) for i in range(13)]
        ranges = [(j, min(j + 8192, 100000)) for j in range(0, 100000, 8192)]
        self.assertEqual([(r["start"], r["stop"]) for r in rows], ranges)
        self.assertEqual([r["count"] for r in rows], [8192] * 12 + [1696])
        self.assertEqual([r["sum"] for r in rows],
                         [sum(range(lo, hi)) for lo, hi in ranges])

    def test_recover_reordered_serialized_receipts_without_reprocessing(self):
        receipts = [self.calc.make_chunk(i) for i in reversed(range(13))]
        incoming = json.loads(json.dumps(receipts))
        with patch.object(self.calc, "make_chunk", side_effect=AssertionError("no replay")):
            result = self.calc.recover_chunks(iter(incoming))
        self.assertEqual(result, {"records": 100000, "chunks": 13, "sum": 4999950000})

    def test_reject_missing_and_duplicate_chunk_even_with_expected_row_count(self):
        rows = [self.calc.make_chunk(i) for i in range(13)]
        with self.assertRaisesRegex(ValueError, "missing_chunk"):
            self.calc.recover_chunks(rows[:-1])
        with self.assertRaisesRegex(ValueError, "duplicate_chunk"):
            self.calc.recover_chunks(rows[:-1] + [rows[0]])

    def test_reject_corrupt_spans_counts_totals_and_non_integer_fields(self):
        rows = [self.calc.make_chunk(i) for i in range(13)]
        for update in ({"start": 1}, {"count": 0}, {"stop": 8193},
                       {"sum": rows[0]["sum"] + 1}, {"id": True}, {"id": 13},
                       {"unrecognized": 0}, {"count": 8192.0}):
            with self.subTest(update=update), self.assertRaisesRegex(ValueError, "invalid_chunk"):
                self.calc.recover_chunks([{**rows[0], **update}, *rows[1:]])
        for bad in (-1, 13, False, 1.0):
            with self.subTest(chunk=bad), self.assertRaisesRegex(ValueError, "invalid_chunk"):
                self.calc.make_chunk(bad)

    def test_executable_recovers_exactly_and_labels_dask_as_not_run(self):
        got = subprocess.run([sys.executable, "-I", "-S", "-B", str(ENTRY)],
                             capture_output=True, check=True, timeout=8)
        self.assertEqual(got.stderr, b"")
        self.assertLessEqual(len(got.stdout), 4000)
        result = json.loads(got.stdout)
        self.assertFalse(result["dask_ran"])
        self.assertEqual(result["summary"], {"records": 100000, "chunks": 13,
                                             "sum": 4999950000})
        self.assertEqual(result["rejected"], ["missing_chunk", "duplicate_chunk",
                                             "invalid_chunk"])
        self.assertEqual([r["id"] for r in result["receipts"]],
                         list(reversed(range(13))))


if __name__ == "__main__":
    unittest.main()
