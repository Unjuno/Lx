"""Unit tests only for the wrapper's public gate; upstream kernel is stubbed."""
import types
import unittest
from unittest.mock import patch
import numpy as np
from build_lx_bootstrap import INIT

def run_for(bounds, data=(1.,2.)):
    backend = types.ModuleType("lx_bootstrap._resampling")
    calls = []
    def fake(samples, fn, **kwargs):
        calls.append((samples,fn,kwargs))
        return types.SimpleNamespace(confidence_interval=types.SimpleNamespace(low=bounds[0],high=bounds[1]))
    backend.bootstrap = fake
    scope = {"__name__":"lx_bootstrap","__package__":"lx_bootstrap"}
    with patch.dict("sys.modules",{"lx_bootstrap._resampling":backend}):
        exec(compile(INIT,"lx_bootstrap/__init__.py","exec"),scope)
    return scope["percentile_mean"](data,seed=172,n_resamples=199), calls

class FiniteBounds(unittest.TestCase):
    def test_reject_each_nonfinite_bound(self):
        for case in [(float("nan"),1.),(1.,float("inf")),(-float("inf"),2.)]:
            with self.subTest(case=case),self.assertRaisesRegex(ValueError,"nonfinite"):
                run_for(case,(1.e308,1.e308))
    def test_keep_results_and_reference_configuration(self):
        a,calls=run_for((4.5,12.506250000000001))
        b,second=run_for((4.5,12.506250000000001))
        self.assertEqual(a,b)
        self.assertEqual(a,(4.5,12.506250000000001))
        self.assertIs(calls[0][1],np.mean)
        k=calls[0][2]
        self.assertEqual((k["method"],k["batch"],k["n_resamples"]),("percentile",64,199))
        self.assertEqual(k["rng"].integers(1024),second[0][2]["rng"].integers(1024))

if __name__ == "__main__":
    unittest.main()
