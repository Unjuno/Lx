"""Synthetic tests: no private ffi.h or actual compiler stdout is embedded."""
import hashlib
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "verify_cts_layout.py"

# Hand-written minimal layout fixture, not a captured actual compiler object or dump.
FIXTURE = """*** Dumping AST Record Layout
         0 | struct synthetic_unused
         0 |   int dummy
           | [sizeof=4, align=4]

*** Dumping AST Record Layout
         0 | struct synthetic_type
         0 |   size_t size
         4 |   unsigned short alignment
         6 |   unsigned short type
         8 |   struct _ffi_type ** elements
           | [sizeof=12, align=4]

*** Dumping AST Record Layout
         0 | struct synthetic_cif
         0 |   ffi_abi abi
         4 |   unsigned int nargs
         8 |   ffi_type ** arg_types
        12 |   ffi_type * rtype
        16 |   unsigned int shape
        20 |   unsigned char return_kind
        21 |   unsigned char[5] argument_kind
           | [sizeof=28, align=4]
"""

class LayoutTests(unittest.TestCase):
    def module(self):
        self.assertTrue(SCRIPT.is_file(), "layout verifier implementation missing")
        spec = importlib.util.spec_from_file_location("verify_cts_layout", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_exact_two_layouts(self):
        out = self.module().verify_layout_dump(FIXTURE.encode())
        self.assertEqual(out["ffi_type"]["size"], 12)
        self.assertEqual(out["ffi_cif"]["size"], 28)
        self.assertEqual(out["ffi_type"]["align"], 4)
        self.assertEqual([v["offset"] for v in out["ffi_cif"]["members"]], [0,4,8,12,16,20,21])
        self.assertEqual(out["ffi_cif"]["members"][-1]["arrayLength"], 5)

    def test_wrong_offset_rejected(self):
        with self.assertRaises(ValueError):
            self.module().verify_layout_dump(FIXTURE.replace("  21 |", "  22 |").encode())

    def test_wrong_size_rejected(self):
        with self.assertRaises(ValueError):
            self.module().verify_layout_dump(FIXTURE.replace("sizeof=28", "sizeof=32").encode())

    def test_wrong_alignment_rejected(self):
        with self.assertRaises(ValueError):
            self.module().verify_layout_dump(FIXTURE.replace("sizeof=12, align=4","sizeof=12, align=8").encode())

    def test_wrong_type_rejected(self):
        with self.assertRaises(ValueError):
            self.module().verify_layout_dump(FIXTURE.replace("unsigned int nargs", "unsigned long nargs").encode())

    def test_wrong_array_length_rejected(self):
        with self.assertRaises(ValueError):
            self.module().verify_layout_dump(FIXTURE.replace("unsigned char[5] argument_kind", "unsigned char[6] argument_kind").encode())

    def test_duplicate_layout_rejected(self):
        with self.assertRaises(ValueError):
            self.module().verify_layout_dump((FIXTURE + FIXTURE).encode())

    def test_missing_record_rejected(self):
        with self.assertRaises(ValueError):
            self.module().verify_layout_dump(FIXTURE.split("*** Dumping AST Record Layout")[-1].encode())

    def test_extra_direct_field_rejected(self):
        with self.assertRaises(ValueError):
            self.module().verify_layout_dump(FIXTURE.replace("           | [sizeof=28", "        25 |   unsigned char extra\n           | [sizeof=28").encode())

    def test_header_pin_is_exact(self):
        module = self.module()
        content = b"synthetic fixture bytes"
        pin = [len(content), hashlib.sha256(content).hexdigest()]
        module.check_header(content, pin)
        with self.assertRaises(ValueError):
            module.check_header(b"synthetic fixture byteX", pin)

    def test_symlink_and_oversize_rejected(self):
        module = self.module()
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "fixture.txt"
            path.write_bytes(b"abcd")
            self.assertEqual(module.read_regular(path, 4), b"abcd")
            with self.assertRaises((ValueError, OSError)):
                module.read_regular(path, 3)
            link = Path(d) / "link.txt"
            link.symlink_to(path)
            with self.assertRaises((ValueError, OSError)):
                module.read_regular(link, 4)

    def test_comparison_reports_dump_digest_and_no_runtime_claim(self):
        module = self.module()
        header = b"synthetic fixture bytes"
        pin = [len(header), hashlib.sha256(header).hexdigest()]
        payload = FIXTURE.encode()
        self.assertTrue(hasattr(module, "compare"), "comparison result producer missing")
        out = module.compare(header, payload, pin)
        self.assertEqual(out["layoutDumpPin"], [len(payload), hashlib.sha256(payload).hexdigest()])
        self.assertFalse(out["suppliedDumpProvenanceVerified"])
        self.assertFalse(out["runtimeVerified"])

    def test_cli_bad_header_is_failure_without_input_path_echo(self):
        with tempfile.TemporaryDirectory() as d:
            header = Path(d) / "synthetic_not_actual.h"
            dump = Path(d) / "synthetic_layout.txt"
            header.write_bytes(b"wrong")
            dump.write_text(FIXTURE)
            p = subprocess.run([sys.executable,"-IB",str(SCRIPT),"--header",str(header),"--layout-dump",str(dump)],
                               capture_output=True,text=True,check=False)
            self.assertEqual(p.returncode, 2)
            self.assertIn("header pin mismatch", p.stderr)
            self.assertNotIn(str(header), p.stderr)

    def test_cli_help(self):
        p = subprocess.run([sys.executable,"-IB",str(SCRIPT),"--help"],capture_output=True,text=True,check=False)
        self.assertEqual(p.returncode, 0)
        self.assertIn("--layout-dump", p.stdout)

if __name__ == "__main__":
    unittest.main()
