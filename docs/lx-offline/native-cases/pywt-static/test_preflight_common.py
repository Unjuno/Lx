"""Offline behavior and provenance checks: no actual compiler, WASI or cache."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import preflight_common as p

WASM = b"\0asm\x01\0\0\0"
C_NAMES = ("size_log2", "dwt_buffer_length", "reconstruction_buffer_length", "idwt_buffer_length",
           "swt_buffer_length", "dwt_max_level", "swt_max_level")
NM = "\n".join(f"{name} T 0 1" for name in C_NAMES).encode("ascii")
REQUIRED = (("pywt", "common.c"), ("pywt", "common.h"), ("cp_include", "Python.h"),
            ("cp_include", "structmember.h"), ("cp_target", "pyconfig.h"))


def h(raw):
    return hashlib.sha256(raw).hexdigest()


def custom(name):
    n = name.encode()
    return bytes([0, 1 + len(n), len(n)]) + n


class Preflight(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name).resolve()
        self.roots = {}
        for k, name in REQUIRED:
            sub = self.root / k
            sub.mkdir(exist_ok=True)
            self.roots[k] = sub
            (sub / name).write_bytes(name.encode())
        self.product = self.root / "product"
        self.product.mkdir()
        self.obj = self.product / "c-common.o"
        self.obj.write_bytes(WASM + custom("linking"))
        self.dep = self.root / "c-common.d"
        self.files = sorted(self.roots[k] / name for k, name in REQUIRED)
        self.dep.write_text(str(self.obj) + ": " + (" \\" + chr(10) + " ").join(map(str, self.files)) + "\n")
        self.abi = {"fake_pinned_abi": "Synthetic fixture, not actual ABI"}

    def run_nm(self, _nm, *args, cwd, strict):
        self.assertEqual(args, ("--extern-only", "--defined-only", "--format=posix", self.obj))
        self.assertEqual(cwd, self.obj.parent)
        self.assertTrue(strict)
        return NM

    def admit(self):
        deps = p.capture_dependencies(self.dep, self.obj, self.root, self.roots)
        _, info = p.admit_object(self.obj, Path("/fake-llvm-nm"), self.run_nm)
        return p.write_receipt(self.product, "f" * 64, self.abi, deps, info)

    def read(self, sha="f" * 64):
        return p.consume_common(self.product, sha, self.abi, self.roots)

    def test_zero_code_relocation_common_and_exact_same_object(self):
        proof = self.admit()
        self.assertEqual(proof["object_sha256"], h(self.obj.read_bytes()))
        self.assertEqual(proof["object_bytes"], self.obj.stat().st_size)
        self.assertTrue(proof["linking"])
        self.assertFalse(proof["reloc_code"])
        self.assertEqual(self.read(), (self.obj, proof))

    def test_other_provider_must_have_both_section_names(self):
        q = self.product / "c-convolution.o"
        for raw in (WASM + custom("linking"), WASM + custom("reloc.CODE")):
            q.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, "not a relocatable"):
                p.admit_object(q, Path("/fake-llvm-nm"), self.run_nm)

    def test_wrong_common_symbol_cannot_pass(self):
        for wrong in (NM.replace(b"size_log2 T", b"size_log2 W"), NM + b"\nother T 0 2",
                      NM.replace(b"size_log2", b"_PyInit_x"),
                      NM.replace(b"idwt_buffer_length", b"size_log2"), b""):
            with self.subTest(wrong=wrong):
                with self.assertRaisesRegex(ValueError, "official c-common symbols"):
                    p.admit_object(self.obj, Path("/fake-llvm-nm"), lambda *a, **k: wrong)

    def test_read_fails_closed_on_replaced_object_header_or_archive(self):
        self.admit()
        with self.assertRaisesRegex(ValueError, "archive"):
            self.read("c" * 64)
        data = self.obj.read_bytes()
        self.obj.write_bytes(data + custom("producers"))
        with self.assertRaisesRegex(ValueError, "object"):
            self.read()
        self.obj.write_bytes(data)
        (self.roots["cp_include"] / "Python.h").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "dependency"):
            self.read()

    def test_dependency_target_and_closed_roots_required(self):
        missing = self.files[:-1]
        self.dep.write_text(str(self.obj) + ": " + " ".join(map(str, missing)) + "\n")
        with self.assertRaisesRegex(ValueError, "incomplete"):
            p.capture_dependencies(self.dep, self.obj, self.root, self.roots)
        rogue = self.root / "outside.h"
        rogue.write_bytes(b"other")
        self.dep.write_text(str(self.obj) + ": " + " ".join(map(str, self.files + [rogue])) + "\n")
        with self.assertRaisesRegex(ValueError, "outside"):
            p.capture_dependencies(self.dep, self.obj, self.root, self.roots)
        self.dep.write_text("some-other.o: " + " ".join(map(str, self.files)) + "\n")
        with self.assertRaisesRegex(ValueError, "dependency target"):
            p.capture_dependencies(self.dep, self.obj, self.root, self.roots)

    def test_archive_must_contain_the_exact_admitted_member_bytes(self):
        from link_old1d import checked_common_member
        body = b"known member body"
        checked_common_member(body, h(body), len(body))
        for swapped in (b"wrong member body", body[:-1], body + b"x"):
            with self.assertRaisesRegex(ValueError, "archive c-common bytes"):
                checked_common_member(swapped, h(body), len(body))

    def test_rejects_traversing_receipt_without_loading_extra_paths(self):
        self.admit()
        receipt = self.product / "common-receipt.json"
        spec = json.loads(receipt.read_bytes())
        spec["dependencies"].append(["pywt", "../another.h", "0" * 64])
        receipt.write_text(json.dumps(spec))
        with self.assertRaisesRegex(ValueError, "dependency"):
            self.read()


if __name__ == "__main__":
    unittest.main()
