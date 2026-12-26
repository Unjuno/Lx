#!/usr/bin/env python3
"""Pure deterministic source lock and compile-plan tests."""
import copy
import importlib.util
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location("arrow_stock_prepare", Path(__file__).with_name("prepare.py"))
recipe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(recipe)


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.data = recipe.evidence()

    def test_actual_evidence_boundary(self):
        rows = recipe.verify_evidence(self.data)
        self.assertEqual(len(rows), 93)
        self.assertEqual(len(self.data["roles"]), 13)
        self.assertEqual(self.data["measuredBuilderU"]["remainingOutsideIndependentlyConfirmedAndPrior"],22)
        self.assertTrue(all(not x["link"] and not x["guest"] for x in self.data["roles"]))

    def test_source_group_partition(self):
        rows = self.data["sources"]["files"]
        self.assertEqual([sum(x["sourceSet"] == s for x in rows) for s in recipe.SETS],
                         [67, 2, 12, 5, 2, 2, 3])

    def test_missing_source(self):
        d=copy.deepcopy(self.data)
        d["sources"]["files"].pop()
        with self.assertRaises(ValueError):
            recipe.verify_evidence(d)

    def test_duplicate_source(self):
        d=copy.deepcopy(self.data)
        d["sources"]["files"][1]=d["sources"]["files"][0]
        with self.assertRaises(ValueError):
            recipe.verify_evidence(d)

    def test_unsafe_source(self):
        d=copy.deepcopy(self.data)
        d["sources"]["files"][0]["path"]="cpp/src/arrow/../escape.h"
        with self.assertRaises(ValueError):
            recipe.verify_evidence(d)

    def test_wrong_group(self):
        d=copy.deepcopy(self.data)
        d["sources"]["files"][0]["sourceSet"]="stockDictionary2"
        with self.assertRaises(ValueError):
            recipe.verify_evidence(d)

    def test_wrong_role_order(self):
        d=copy.deepcopy(self.data)
        d["roles"][0],d["roles"][1]=d["roles"][1],d["roles"][0]
        with self.assertRaises(ValueError):
            recipe.verify_evidence(d)

    def test_wrong_role_boundary(self):
        d=copy.deepcopy(self.data)
        d["roles"][0]["link"]=True
        with self.assertRaises(ValueError):
            recipe.verify_evidence(d)

    def test_wrong_source_pin(self):
        b=b"official public fixture\n"
        row={**recipe.pin(b),"gitBlob":recipe.git_blob(b)}
        recipe.verify_source(b,row)
        with self.assertRaises(ValueError):
            recipe.verify_source(b+b"x",row)

    def test_fixed_distinct_compile_commands(self):
        r=recipe.make_commands(Path("/overlay"),Path("/sdk"),Path("/out"),self.data)
        self.assertFalse(r["compilerExecuted"])
        self.assertFalse(r["finalLink"])
        self.assertFalse(r["guest"])
        self.assertEqual(len(r["roles"]),13)
        outputs=set()
        for p in r["roles"]:
            a=p["argv"]
            self.assertEqual(a[0],"/sdk/bin/clang-23")
            self.assertEqual(a.count("-c"),1)
            self.assertIn("--target=wasm32-wasip1",a)
            self.assertIn("--no-default-config",a)
            self.assertNotIn("-shared",a)
            obj=a[a.index("-o")+1]
            self.assertTrue(obj.endswith(".obj"))
            self.assertNotIn(obj,outputs)
            outputs.add(obj)
            self.assertEqual(a[a.index("-MF")+1],obj+".d")
        self.assertEqual(len(outputs),13)

    def test_include_roots_for_binary_and_primitive(self):
        r=recipe.make_commands(Path("/overlay"),Path("/sdk"),Path("/out"),self.data)
        by={p["role"]:p["argv"] for p in r["roles"]}
        self.assertEqual([x for x in by["binary"] if x.startswith("-I")],
            ["-I/overlay/stockSmall5/cpp/src","-I/overlay/stockBuilder67/cpp/src",
             "-I/overlay/stockType12/cpp/src"])
        self.assertEqual([x for x in by["builder_primitive"] if x.startswith("-I")],
            ["-I/overlay/stockNestedUnionPrimitive3/cpp/src","-I/overlay/stockBuilder67/cpp/src",
             "-I/overlay/stockSmall5/cpp/src"])

    def test_host_loader_only_env(self):
        r=recipe.make_commands(Path("/overlay"),Path("/sdk"),Path("/out"),self.data,Path("/host-lib"))
        for p in r["roles"]:
            self.assertEqual(p["env"]["LD_LIBRARY_PATH"],"/host-lib")
            self.assertFalse(any("/host-lib" in a for a in p["argv"]))


if __name__=="__main__":
    unittest.main()
