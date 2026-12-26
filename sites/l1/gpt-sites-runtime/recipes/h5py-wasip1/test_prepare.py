"""Local tooling fixtures only; no upstream source, native tool or guest."""
import copy
import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("h5py_prepare", HERE / "prepare.py")
P = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(P)


class PrepareTests(unittest.TestCase):
    def setUp(self):
        self.profile = P.load_profile()
        self.recipe = json.loads((HERE / "recipe.json").read_text())

    def test_exact_roles(self):
        plan = P.make_plan(self.profile)
        for name in ("cython","dependencyOnly","compileOnly"):
            self.assertEqual(tuple(x["role"] for x in plan[name]), P.MODULES)
        self.assertEqual(tuple(x["role"] for x in plan["stockLZF"]), P.LZF)
        self.assertFalse(plan["executed"])
        self.assertIsNone(plan["link"])
        self.assertIsNone(plan["runtime"])

    def test_dependency_and_compile_distinct(self):
        plan = P.make_plan(self.profile)
        for dep, cc in zip(plan["dependencyOnly"], plan["compileOnly"]):
            self.assertIn("-M", dep["argv"])
            self.assertNotIn("-c", dep["argv"])
            self.assertIn("-MD", cc["argv"])
            self.assertIn("-c", cc["argv"])
            self.assertIn("--target=wasm32-wasip1", cc["argv"])
            self.assertIn("-D_WASI_EMULATED_SIGNAL", cc["argv"])

    def test_pure_cython_tool(self):
        plan = P.make_plan(self.profile)
        for job in plan["cython"]:
            self.assertIn(P.CYTHON_MAIN, job["argv"])
            self.assertIn("--compile-time-env=COMPLEX256_SUPPORT=True", job["argv"])
            self.assertIn("<NUMPY_DECLARATIONS>", job["argv"])

    def test_lzf_conditional(self):
        plan = P.make_plan(self.profile)
        self.assertIn("h5z", plan["stockLZF"][0]["requires"])
        self.assertTrue(all("actual filter" in x["requires"] for x in plan["stockLZF"][1:]))

    def test_no_inflated_recipe_claim(self):
        for key in ("runnable","siteActivation"):
            recipe = copy.deepcopy(self.recipe)
            recipe[key] = True
            with self.assertRaises(ValueError):
                P.validate_profile(self.profile, recipe)

    def test_no_inflated_provider_claim(self):
        q = copy.deepcopy(self.profile)
        q["measuredEvidence"]["externalCallableCandidates"]["providerClosure"] = True
        with self.assertRaises(ValueError):
            P.validate_profile(q, self.recipe)

    def test_runtime_abi_not_inferred(self):
        q = copy.deepcopy(self.profile)
        q["profile"]["targetABI"]["runtimeNumPyImported"] = True
        with self.assertRaises(ValueError):
            P.validate_profile(q, self.recipe)

    def test_wrong_role_order(self):
        q = copy.deepcopy(self.profile)
        q["profile"]["modules"].reverse()
        with self.assertRaises(ValueError):
            P.validate_profile(q, self.recipe)

    def test_unsafe_relative(self):
        for path in ("../x","/x","a/../x","a//x","a/./x","a\\x",""):
            with self.assertRaises(ValueError):
                P.relative(path)

    def test_file_pin(self):
        raw = b"fixture only"
        row = {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
               "gitBlob":hashlib.sha1(("blob %d\0" % len(raw)).encode()+raw).hexdigest()}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture"
            path.write_bytes(raw)
            self.assertEqual(P.verify_file(path,row),len(raw))
            path.write_bytes(b"x" * len(raw))
            with self.assertRaises(ValueError):
                P.verify_file(path,row)

    def test_symlink_refused(self):
        raw = b"fixture"
        row = {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "actual").write_bytes(raw)
            (root / "link").symlink_to(root / "actual")
            with self.assertRaises(OSError):
                P.verify_file(root / "link",row)
            (root / "dir").mkdir()
            (root / "dir" / "file").write_bytes(raw)
            (root / "alias").symlink_to(root / "dir",target_is_directory=True)
            with self.assertRaises(OSError):
                P.verify_file(root / "alias" / "file",row)

    def test_source_roster_tamper(self):
        q = copy.deepcopy(self.profile)
        q["source"]["h5pySelectedFiles"][0]["path"] = "../LICENSE"
        with self.assertRaises(ValueError):
            P.validate_profile(q,self.recipe)


if __name__ == "__main__":
    unittest.main()
