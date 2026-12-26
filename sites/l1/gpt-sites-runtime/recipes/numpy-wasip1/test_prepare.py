import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

# Normal repository discovery loads exact files. Isolated source-only checks
# may inject the same module/profile in memory without running target code.
if "P" not in globals():
    spec = importlib.util.spec_from_file_location("numpy_recipe_prepare", Path(__file__).with_name("prepare.py"))
    P = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(P)
if "PROFILE" not in globals():
    PROFILE = json.loads(Path(__file__).with_name("profile.json").read_text(encoding="utf-8"))


def synthetic_ir(profile=PROFILE):
    fields = profile["targetProbe"]["fields"]
    values = profile["targetProbe"]["expectedValues"]
    return (
        'target datalayout = "e-m:e-p:32:32-i64:64"\n'
        'target triple = "wasm32-unknown-wasip1"\n'
        '@lx_numpy_target_values = constant [20 x i32] ['
        + ", ".join("i32 " + str(values[k]) for k in fields)
        + "]\n"
    ).encode()


def synthetic_template(profile=PROFILE):
    values = profile["targetProbe"]["expectedValues"]
    keys = [k for k in values if k.startswith("NPY_SIZEOF_")]
    keys += ["NPY_HAVE_ENDIAN_H", "NPY_NO_SMP", "NPY_VISIBILITY_HIDDEN", "NPY_ABI_VERSION", "NPY_API_VERSION"]
    return ("".join("#mesondefine " + k + "\n" for k in keys)).encode()


class SourceOnlyTest(unittest.TestCase):
    def test_plan_target_roles(self):
        result = P.plan(PROFILE)
        self.assertEqual(result["target"], "wasm32-wasip1")
        self.assertEqual([x["role"] for x in result["stages"]], [
            "target-abi-probe", "selected-source-copy", "target-public-config",
            "stock-multiarray-codegen", "stock-ufunc-codegen", "target-consumer-compile-only",
        ])
        self.assertEqual(result["stages"][1]["baseSelectedPaths"], 88)
        for i in (0, 5):
            self.assertIn("--target=wasm32-wasip1", result["stages"][i]["argv"])
        self.assertIn("-emit-llvm", result["stages"][0]["argv"])
        self.assertIn("-c", result["stages"][5]["argv"])
        for field in ("automaticExecution", "runtimeImport", "fullNumPyBuild", "link", "guest", "siteActivation"):
            self.assertFalse(result[field])

    def test_actual_shape_fixture_parser(self):
        # A synthetic parser fixture, not an actual compiler execution.
        self.assertEqual(P.parse_probe_ir(synthetic_ir(), PROFILE), PROFILE["targetProbe"]["expectedValues"])

    def test_reject_other_target_and_layout(self):
        for b in (synthetic_ir().replace(b"wasip1", b"linux"), synthetic_ir().replace(b"p:32:32", b"p:64:64")):
            with self.assertRaises(P.Hold):
                P.parse_probe_ir(b, PROFILE)

    def test_reject_wrong_value_or_extra(self):
        with self.assertRaises(P.Hold):
            P.parse_probe_ir(synthetic_ir().replace(b"i32 32", b"i32 16", 1), PROFILE)
        with self.assertRaises(P.Hold):
            P.parse_probe_ir(synthetic_ir().replace(b"[20 x i32]", b"[21 x i32]"), PROFILE)

    def test_render_measured_public_macros(self):
        result = P.render_config(synthetic_template(), PROFILE["targetProbe"]["expectedValues"], PROFILE)
        self.assertIn(b"#define NPY_SIZEOF_LONGDOUBLE 16\n", result)
        self.assertIn(b"#define NPY_SIZEOF_COMPLEX_LONGDOUBLE 32\n", result)
        self.assertIn(b"#define NPY_NO_SMP 1\n", result)
        self.assertIn(b"#define NPY_ABI_VERSION 0x02000000\n", result)
        self.assertNotIn(b"#mesondefine", result)

    def test_reject_missing_and_unknown_template(self):
        for t in (synthetic_template().replace(b"#mesondefine NPY_NO_SMP\n", b""),
                  synthetic_template() + b"#mesondefine UNKNOWN\n",
                  synthetic_template() + b"#mesondefine NPY_NO_SMP\n"):
            with self.assertRaises(P.Hold):
                P.render_config(t, PROFILE["targetProbe"]["expectedValues"], PROFILE)

    def test_cpu_derivative_inverse_without_impersonation(self):
        # Synthetic C text only. Stock production input is separately pinned by Git and SHA.
        stock = b"#if defined(OTHER)\n    #define OTHER_CPU\n#elif defined(__EMSCRIPTEN__)\n    #define NPY_CPU_WASM\n#else\n    #error Unknown CPU\n#endif\n"
        p = copy.deepcopy(PROFILE)
        row = p["cpuHeader"]
        row["stockPin"] = P.pin(stock)
        row["gitBlobSHA1"] = hashlib.sha1(b"blob " + str(len(stock)).encode() + b"\0" + stock).hexdigest()
        new = row["newBranch"].encode()
        offset = stock.index(b"#else\n")
        derived = stock[:offset] + new + stock[offset:]
        row["derivedPin"] = P.pin(derived)
        self.assertEqual(P.cpu_derivative(stock, p), derived)
        self.assertEqual(derived.replace(new, b""), stock)
        self.assertNotIn(b"#define __EMSCRIPTEN__", derived)
        with self.assertRaises(P.Hold):
            P.cpu_derivative(stock + b" ", p)

    def test_reject_lexical_escape_before_fs(self):
        for name in ("../outside", "/absolute", "pkg/../outside", "pkg\\outside", "pkg//file"):
            with self.assertRaises(P.Hold):
                P.relative(Path("/nonexistent"), name)

    def test_profile_evidence_boundaries(self):
        self.assertEqual(len(PROFILE["installedHeaders"]), 25)
        destinations = {x["dest"] for x in PROFILE["installedHeaders"]}
        self.assertEqual(len(destinations), 25)
        self.assertEqual(len(destinations | {"include/numpy/_numpyconfig.h", "include/numpy/__multiarray_api.h", "include/numpy/__ufunc_api.h"}), 28)
        self.assertEqual(len(PROFILE["codegenInputs"]), 59)
        self.assertEqual(PROFILE["evidence"]["generatedPyArrayFromAnySlot"], 69)
        self.assertTrue(PROFILE["evidence"]["generatedPyArrayFromAnySlotJoined"])
        self.assertEqual(PROFILE["evidence"]["consumerStrongTypedD"]["wire"], [[127], [127]])
        for field in ("formalSite", "fullNumPyBuild", "targetRuntimeImport", "targetExecution", "link"):
            self.assertFalse(PROFILE["evidence"][field])


if __name__ == "__main__":
    unittest.main()
