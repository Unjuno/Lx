"""Check every sample against the locked engineering case's analytic formula."""
from decimal import Decimal, localcontext
from pathlib import Path
import json
import subprocess
import sys
import unittest

import wasi_legacy_step as step


def reference(times, values):
    if len(times)!=101 or len(values)!=101:
        raise ValueError("101 complete samples required")
    with localcontext() as c:
        c.prec=60
        return max(abs(Decimal.from_float(y)-(1-(-Decimal.from_float(t)).exp()))
                   for t,y in zip(times,values,strict=True))


class LegacyStep(unittest.TestCase):
    def test_binary64_legacy_grid_and_all_reference_values(self):
        result=step.specimen()
        t,y=result["times_s"],result["outputs"]
        self.assertEqual(t,[i*.05 for i in range(100)]+[5.0])
        self.assertEqual(y[0],0.0)
        self.assertEqual(len(y),101)
        self.assertLess(reference(t,y),Decimal("1e-10"))
        self.assertTrue(all(0<=a<b<1 for a,b in zip(y,y[1:])))

    def test_rejects_one_perturbed_sample_even_if_endpoint_is_unchanged(self):
        result=step.specimen()
        t,y=result["times_s"],result["outputs"].copy()
        y[33]+=1e-8
        self.assertGreater(reference(t,y),Decimal("1e-10"))
        with self.assertRaises(ValueError):
            reference(t,y[:-1])

    def test_json_stdout_has_room_and_retains_every_value(self):
        r=subprocess.run([sys.executable,"-B",str(Path(step.__file__))],capture_output=True,timeout=4)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(r.stderr,b"")
        self.assertTrue(r.stdout.endswith(b"\n"))
        self.assertLess(len(r.stdout),4000)
        self.assertEqual(json.loads(r.stdout),step.specimen())


if __name__=="__main__":
    unittest.main()
