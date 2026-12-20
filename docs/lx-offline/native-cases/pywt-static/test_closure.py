import unittest
from closure_plan import OBJECTS, audit, plan


class SymbolsTests(unittest.TestCase):
    def setUp(self):
        self.complete = {file: f"{init} T 10 20" if init else f"kernel_{file[2:-2]} T 10 20"
                         for file, init in OBJECTS.items()}
        self.base = "extern PyObject *PyInit__base_module(void);"

    def test_complete_plan_is_not_an_execution_result(self):
        r = audit(self.complete, self.base)
        self.assertEqual(r["new_objects"], 9)
        self.assertEqual(r["registry"]["pywt._extensions._pywt"], "PyInit__pywt")
        self.assertEqual((r["links_performed"], r["guest_runs"]), (0, 0))
        self.assertEqual(plan()["compiled_once"]["retained_run_artifacts"], 0)

    def test_missing_transitive_module_refused(self):
        del self.complete["_cwt.o"]
        with self.assertRaisesRegex(ValueError, "incomplete"):
            audit(self.complete, self.base)

    def test_weak_initializer_refused(self):
        self.complete["_dwt.o"] = "PyInit__dwt W 10 20"
        with self.assertRaisesRegex(ValueError, "unexpected static initializer"):
            audit(self.complete, self.base)

    def test_link_collision_refused(self):
        self.complete["c-common.o"] += "\nshared T 10 20"
        self.complete["c-wt.o"] += "\nshared D 10 20"
        with self.assertRaisesRegex(ValueError, "duplicate strong symbol"):
            audit(self.complete, self.base)

    def test_base_collision_refused(self):
        with self.assertRaisesRegex(ValueError, "base CPython initializer collision"):
            audit(self.complete, self.base + "\nextern PyObject *PyInit__swt(void);")

    def test_malformed_or_empty_base_refused(self):
        with self.assertRaisesRegex(ValueError, "missing base"):
            audit(self.complete, "")
        self.complete["_pywt.o"] += "\nunknown T"
        with self.assertRaisesRegex(ValueError, "invalid nm row"):
            audit(self.complete, self.base)
