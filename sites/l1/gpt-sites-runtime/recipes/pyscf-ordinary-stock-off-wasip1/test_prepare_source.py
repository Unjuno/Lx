"""Synthetic-only tests for the ordinary OFF source-profile verifier."""
import copy
import hashlib
import tempfile
from pathlib import Path
import unittest

import prepare_source as v


class SourceProfileTests(unittest.TestCase):
    def test_profile_exact(self):
        p = v.read_profile()
        by_name = v.validate_profile(p)
        self.assertEqual(len(by_name), 54)
        self.assertEqual(len(p["roleFlags"]), 28)
        self.assertFalse(p["config"]["withF12"])

    def test_unsafe_paths(self):
        for name in ("/tmp/x", "../x", "a/../b", "a//b", "a\\b", ".git/x", "x:y"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                v.safe_relative(name)

    def test_duplicate_json_key(self):
        with self.assertRaises(ValueError):
            v.unique_pairs([("a", 1), ("a", 2)])

    def test_regular_sha_git(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "source.c"
            data = b"int f(void) { return 7; }\n"
            p.write_bytes(data)
            self.assertEqual(v.read_pinned(p, v.digest_pin(data), v.git_digest(data), keep=True), data)

    def test_symlink_not_regular(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "real"
            p.write_bytes(b"x")
            q = Path(td) / "alias"
            q.symlink_to(p)
            with self.assertRaises(ValueError):
                v.read_pinned(q, v.digest_pin(b"x"), v.git_digest(b"x"))

    def test_wrong_hash_and_git(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "source"
            p.write_bytes(b"x")
            with self.assertRaises(ValueError):
                v.read_pinned(p, [1, "0"*64])
            with self.assertRaises(ValueError):
                v.read_pinned(p, v.digest_pin(b"x"), "0"*40)

    def test_no_f12_flag(self):
        p = copy.deepcopy(v.read_profile())
        p["roleFlags"][0]["flags"].append("-DWITH_F12")
        with self.assertRaises(ValueError):
            v.validate_profile(p)

    def test_duplicate_role(self):
        p = copy.deepcopy(v.read_profile())
        p["roleFlags"][1]["role"] = p["roleFlags"][0]["role"]
        with self.assertRaises(ValueError):
            v.validate_profile(p)

    def test_stock_template_inverse(self):
        stock = b"#cmakedefine A\n#define B @VALUE@\n"
        derived = b"#define A\n#define B 9\n"
        row = {"templatePin":v.digest_pin(stock), "templateGit":v.git_digest(stock),
               "pin":v.digest_pin(derived),"replacements":[
                   {"from":"#cmakedefine A","to":"#define A"},
                   {"from":"#define B @VALUE@","to":"#define B 9"}]}
        self.assertEqual(v.derive_header(stock,row), derived)
        bad = copy.deepcopy(row)
        bad["replacements"][0]["from"] = "#cmakedefine Z"
        with self.assertRaises(ValueError):
            v.derive_header(stock,bad)

    def test_plan_is_not_execution(self):
        p = v.read_profile()
        role = p["roleFlags"][0]["role"]
        dep = v.project_plan(p,role,"M")
        obj = v.project_plan(p,role,"c")
        self.assertIn("-M",dep["argv"])
        self.assertIn("-c",obj["argv"])
        self.assertNotIn("-DWITH_F12",obj["argv"])
        self.assertFalse(dep["execute"])
        self.assertFalse(obj["execute"])
        with self.assertRaises(ValueError):
            v.project_plan(p,"unknown/role","c")


if __name__ == "__main__":
    unittest.main()
