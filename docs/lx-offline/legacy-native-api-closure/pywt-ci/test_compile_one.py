from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compile_one import allowed, custom_sections, numpy_headers, verify_pin


class GateTests(unittest.TestCase):
    def test_pin_mismatch_logs_both_digests_and_stops(self):
        out = StringIO()
        with redirect_stdout(out), self.assertRaisesRegex(ValueError, "target ABI"):
            verify_pin("pyconfig.h", "a" * 64, "b" * 64)
        proof = json.loads(out.getvalue())
        self.assertEqual(proof, {"asset": "pyconfig.h", "expected": "a" * 64,
                                 "observed": "b" * 64, "status": "blocked_target_pin_mismatch"})

    def test_pin_equal(self):
        h = sha256(b"header").hexdigest()
        self.assertIsNone(verify_pin("target", h, h))

    def test_only_public_https(self):
        self.assertTrue(allowed("https://github.com/WebAssembly/wasi-sdk"))
        for x in ("http://github.com/", "https://github.com.evil.test/",
                  "https://user:pass@github.com/", "file:///tmp/python"):
            self.assertFalse(allowed(x))

    def test_custom_section_not_just_substring(self):
        version = b"\0asm\x01\0\0\0"
        self.assertEqual(custom_sections(version + b"\0\x08\x07linking"), {"linking"})
        self.assertEqual(custom_sections(version + b"\x01\x07linking"), set())
        with self.assertRaises(ValueError):
            custom_sections(version + b"\0\x0b\x07linking")

    def test_header_plan_refuses_host_file(self):
        with TemporaryDirectory() as tmp:
            top = Path(tmp)
            host = top / "host.h"
            host.write_bytes(b"not a target header")
            plan = {"headers": {str(host): {"destination": "{py_platlib}/numpy/_core/include/host.h"}}}
            with self.assertRaisesRegex(ValueError, "non-target include source"):
                numpy_headers(plan, top / "build", top / "source", top / "include")
