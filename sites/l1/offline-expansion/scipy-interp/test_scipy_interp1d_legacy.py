"""Independent exact rational oracle and host SciPy check."""
from fractions import Fraction
import json
from pathlib import Path
import unittest

from scipy_interp1d_legacy import run_case

HERE=Path(__file__).resolve().parent

def fixture():
    return json.loads((HERE/"interp-input.json").read_text())


def exact(f):
    x,y=[list(map(Fraction,f[k])) for k in ("x","y")]
    out=[]
    for q in map(Fraction,f["q"]):
        i=next(i for i in range(len(x)-1) if x[i]<=q<=x[i+1])
        out.append(y[i]+(q-x[i])*(y[i+1]-y[i])/(x[i+1]-x[i]))
    return [float(r) for r in out]


class TestRealLegacyInterpolation(unittest.TestCase):
    def test_data_and_boundaries(self):
        f=fixture()
        got=run_case(f)
        self.assertEqual(got["in_range"],exact(f))
        self.assertEqual(got["in_range"],[5,6,3,1.25,2,2,-1])
        self.assertEqual(got["boundary_rejections"],["lower","upper","mixed_lower","mixed_upper"])
        self.assertEqual(got["asymmetric_fill"],[59.5,6,-101.25,5])
        self.assertLess(got["low_ulp"],-2)
        self.assertGreater(got["high_ulp"],4)

    def test_unsorted_knots_refused(self):
        f=fixture();f["x"]=[-2,1,0,4]
        with self.assertRaisesRegex(ValueError,"strictly increasing"):
            run_case(f)

    def test_old_schema_invalid_nonfinite_refused(self):
        f=fixture();f["y"][0]=float("inf")
        with self.assertRaisesRegex(ValueError,"finite"):
            run_case(f)


if __name__=="__main__":
    unittest.main()
