"""Host tests for legacy matrix backward and a distinct nonlinear HVP."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

import numpy as np

ENTRY = Path(__file__).with_name("wasi_autograd_matrix_backward.py")


class MatrixBackwardTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(ENTRY.is_file(), "matrix reverse-mode candidate not yet implemented")
        s = importlib.util.spec_from_file_location("autograd_matrix_candidate", ENTRY)
        self.c = importlib.util.module_from_spec(s)
        s.loader.exec_module(self.c)

    def test_exact_legacy_matrix_backward(self):
        x = np.array([[1,2],[3,4]], dtype=np.float32)
        r = self.c.quadratic_backward(x)
        self.assertEqual(r, {"shape":[2,2],"dtype":"float32","loss":30.0,
                             "gradient":[[2.0,4.0],[6.0,8.0]]})

    def test_independent_analytic_mixed_hessian_vector(self):
        x = np.array([[1,2],[3,4]], dtype=np.float64)
        v = np.array([[1,-2],[0.5,3]], dtype=np.float64)
        got = self.c.nonlinear_backward(x, v)
        self.assertEqual(got["loss"],34)
        self.assertEqual(got["gradient"],[[-14,16],[14,4]])
        self.assertEqual(got["hvp"],[[86,-74],[-55,26]])
        self.assertEqual(got["directional"],-27)

    def test_off_axis_direction_and_centered_plain_numpy_oracle(self):
        x = np.array([[0.5,-1.25],[2.0,1.75]], dtype=np.float64)
        v = np.array([[1,0.125],[-0.375,-2]], dtype=np.float64)
        e = 2.0**-15
        def independent_gradient(m):
            a,b,c,d = m.ravel()
            det = a*d-b*c
            return 2*m+2*det*np.array([[d,-c],[-b,a]])
        want = (independent_gradient(x+e*v)-independent_gradient(x-e*v))/(2*e)
        got = self.c.nonlinear_backward(x, v)
        self.assertEqual(got["gradient"],independent_gradient(x).tolist())
        np.testing.assert_allclose(got["hvp"],want,rtol=0,atol=1e-7)

    def test_bad_shapes_dtypes_and_values_refused(self):
        with self.assertRaises(ValueError):
            self.c.quadratic_backward(np.zeros(4,dtype=np.float32))
        with self.assertRaises(ValueError):
            self.c.quadratic_backward(np.zeros((2,2),dtype=np.float64))
        for a in (np.inf,np.nan,10001.0):
            with self.subTest(value=a), self.assertRaises(ValueError):
                self.c.nonlinear_backward(np.full((2,2),a),np.ones((2,2)))
        with self.assertRaises(ValueError):
            self.c.nonlinear_backward(np.ones((2,2)),np.ones(4))

    def test_script_exercises_both_operations_with_small_output(self):
        p = subprocess.run([sys.executable,"-B",str(ENTRY)],check=True,
                           capture_output=True,timeout=5)
        self.assertEqual(p.stderr,b"")
        self.assertLessEqual(len(p.stdout),1024)
        r = json.loads(p.stdout)
        self.assertEqual(r["autograd"],"1.9.1")
        self.assertEqual(r["legacy"]["gradient"],[[2,4],[6,8]])
        self.assertEqual(r["mixed"]["hvp"],[[86,-74],[-55,26]])


if __name__ == "__main__":
    unittest.main()
