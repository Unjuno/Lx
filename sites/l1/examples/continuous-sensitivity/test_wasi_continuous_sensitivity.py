"""Acceptance for continuous sensitivity, distinct from the discrete table case."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

ENTRY = Path(__file__).with_name("wasi_continuous_sensitivity.py")


class ContinuousSensitivity(unittest.TestCase):
    def setUp(self):
        self.assertTrue(ENTRY.is_file(), "continuous sensitivity not yet implemented")
        spec = importlib.util.spec_from_file_location("continuous_sensitivity",ENTRY)
        self.fixture = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.fixture)

    def assert_indices(self, got):
        for key in ("first_order", "total_order"):
            self.assertEqual(len(got[key]), 2)
            for value, want in zip(got[key], (0.2,0.8)):
                self.assertLessEqual(abs(value-want),0.04)
        self.assertEqual(got["evaluations"],2048)

    def test_actual_2048_model_evaluations_and_pick_freeze_layout(self):
        seen=[]
        def model(x,y):
            seen.append((x,y))
            return x+2*y
        got=self.fixture.estimate(model)
        self.assertEqual(len(seen),2048)
        self.assertEqual(len(set(seen)),2048)
        self.assertEqual(seen[0],(.5,1/3))
        self.assertEqual(seen[3],(1/5,1/7))
        for i in range(0,len(seen),4):
            a,ab0,ab1,b=seen[i:i+4]
            self.assertEqual(ab0,(b[0],a[1]))
            self.assertEqual(ab1,(a[0],b[1]))
            self.assertTrue(all(0.0<=v<1.0 for p in (a,ab0,ab1,b) for v in p))
        self.assert_indices(got)

    def test_known_analytic_variance_decomposition(self):
        self.assert_indices(self.fixture.estimate(lambda x,y:x+2*y))

    def test_translation_scale_invariance(self):
        a=self.fixture.estimate(lambda x,y:x+2*y)
        b=self.fixture.estimate(lambda x,y:17-3*(x+2*y))
        for key in ("first_order","total_order"):
            for x,y in zip(a[key],b[key]):
                self.assertLessEqual(abs(x-y),1e-12)

    def test_missing_observations_and_zero_variance_refused(self):
        for f in (lambda x,y:2,lambda x,y:float("nan"),lambda x,y:True):
            with self.subTest(model=f),self.assertRaises(ValueError):
                self.fixture.estimate(f)

    def test_standalone_cli_without_scipy_salib_or_original_sampler(self):
        p=subprocess.run([sys.executable,"-I","-S","-B",str(ENTRY)],check=True,
                         capture_output=True,timeout=8)
        self.assertEqual(p.stderr,b"")
        self.assertLessEqual(len(p.stdout),4000)
        got=json.loads(p.stdout)
        self.assert_indices(got)
        self.assertIs(got["original_sampler_ran"],False)
        self.assertIs(got["salib_ran"],False)
        self.assertEqual(got["sampler"],"halton_2_3_5_7")


if __name__ == "__main__":
    unittest.main()
