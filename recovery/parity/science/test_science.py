"""Stdlib-only oracle tests. No job, network or scientific packages required."""
import hashlib
from pathlib import Path
import unittest

from check_science import validate


SAMPLE = {
    "tree_attribution": b'{"baseline":0,"phi":[0.5,0.5],"pred":[0,0,0,1]}\n',
    "fixed_clusters": b'{"centers":[[-3.0,0.0],[3.0,0.0]],"labels":[0,0,0,1,1,1],"sse":8.0}\n',
    "bounded_optimum": b'[[0.25,5.0],[1.0,6.0]]\n',
}


class TestScience(unittest.TestCase):
    def test_references(self):
        for case, raw in SAMPLE.items():
            with self.subTest(case=case):
                self.assertEqual(validate(case, raw), hashlib.sha256(raw).hexdigest())
                source = Path(__file__).with_name(case + ".py").read_bytes()
                self.assertTrue(0 < len(source) <= 16384)
                compile(source, case, "exec")

    def test_wrong_result(self):
        for case, old, new in [
            ("tree_attribution", b"0.5,0.5", b"1.0,0.0"),
            ("tree_attribution", b"0,0,0,1", b"0,0,1,1"),
            ("tree_attribution", b'"baseline":0', b'"baseline":false'),
            ("fixed_clusters", b"8.0", b"NaN"),
            ("fixed_clusters", b"-3.0", b"-2.0"),
            ("fixed_clusters", b"0,0,0,1", b"0,0,1,1"),
            ("bounded_optimum", b"1.0", b"1.5"),
            ("bounded_optimum", b"5.0", b"5.1"),
        ]:
            with self.subTest(case=case, new=new), self.assertRaises(ValueError):
                validate(case, SAMPLE[case].replace(old, new))

    def test_wrong_capture(self):
        for case, raw in SAMPLE.items():
            for bad in (b"", raw[:-1], raw + raw, raw + b" " * 4001, b"\xff", raw + b"warning\n"):
                with self.subTest(case=case, length=len(bad)), self.assertRaises(ValueError):
                    validate(case, bad)
        with self.assertRaises(ValueError):
            validate("unknown", SAMPLE["tree_attribution"])


if __name__ == "__main__":
    unittest.main()
