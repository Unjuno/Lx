"""Smoke for the isolated upstream percentile profile (not L1 evidence)."""
import sys
import unittest
from pathlib import Path
import numpy as np
from scipy.stats import bootstrap as reference

if len(sys.argv) != 2:
    raise SystemExit("usage: smoke_lx_bootstrap.py BUILT_ZIP")
sys.path.insert(0,str(Path(sys.argv.pop()).resolve()))
from lx_bootstrap import percentile_mean

class Percentile(unittest.TestCase):
    def test_matches_reference_and_repeated_seed(self):
        vals = [1.,2.,4.,7.,9.,10.,13.,20.]
        a = percentile_mean(vals,n_resamples=199,seed=172)
        r = reference((np.array(vals),),np.mean,method="percentile",n_resamples=199,
                      batch=64,rng=np.random.default_rng(172))
        np.testing.assert_allclose(a, [r.confidence_interval.low,r.confidence_interval.high],
                                   rtol=0,atol=1e-12)
        self.assertEqual(a,percentile_mean(vals,n_resamples=199,seed=172))
        self.assertTrue(1<=a[0]<=a[1]<=20)
        print("reference interval:",a)
    def test_degenerate_and_input_gate(self):
        self.assertEqual(percentile_mean([4.,4.,4.],seed=12),(4.,4.))
        for v in ([],[1.],[1.,float("nan")],[[1.],[2.]]):
            with self.assertRaises(ValueError):
                percentile_mean(v)
        with self.assertRaises(ValueError):
            percentile_mean([1.,2.],n_resamples=4097)

if __name__ == "__main__":
    unittest.main()
