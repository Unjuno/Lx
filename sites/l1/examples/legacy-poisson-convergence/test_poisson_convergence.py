"""Independently verify the fixed load, norm and convergence math off-line."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from math import pi, sin, sqrt

import numpy as np
import wasi_poisson_missing_sizes as p

REF={8:.02113367133382839,32:.0013504396716634975}


class PoissonParity(unittest.TestCase):
    def test_sine_solver_matches_distinct_sine_mode(self):
        n=8
        i,j=np.mgrid[1:n,1:n]
        mode=np.sin(pi*i/n)*np.sin(3*pi*j/n)
        eigen=4*(sin(pi/(2*n))**2+sin(3*pi/(2*n))**2)
        got=p.sine_solve(n,eigen*mode)
        np.testing.assert_allclose(got,mode,rtol=0,atol=4e-14)

    def test_missing_sizes_match_fixed_legacy_metrics_and_old_sparse_route(self):
        # The old independently established CSR/stiffness assembly is used
        # only on 8 and 32. Do not re-solve the retained 16-axis case.
        old=Path(__file__).resolve().parent.parent/"wasi_fem_2d.py"
        namespace={"__name__":"existing_fem"}
        exec(compile(old.read_bytes(),str(old),"exec"),namespace)
        for n in (8,32):
            got=p.solve_case(n)
            reference=namespace["solve_square"](n)
            self.assertEqual(got["dofs"],(n+1)**2)
            self.assertEqual(got["triangles"],2*n*n)
            self.assertEqual(got["boundary_max"],0)
            self.assertAlmostEqual(got["l2_error"],REF[n],delta=5e-13)
            self.assertAlmostEqual(got["l2_error"],reference["l2_error"],delta=5e-13)
            self.assertLess(got["relative_residual_l2"],1e-9)

    def test_middle_bound_uses_load_only_not_another_solve(self):
        rhs,*_=p.assemble(16)
        cap=np.max(np.abs(rhs))
        self.assertTrue(np.all(rhs[6:9,6:9]>=sin(3*pi/8)**2*cap))
        analytic=15e-10/(3*sin(3*pi/8)**2)
        self.assertLessEqual(15e-10*cap/np.linalg.norm(rhs),analytic)
        self.assertLess(analytic,1e-9)
        for n in (16,7,33,True):
            with self.assertRaises(ValueError): p.solve_case(n)

    def test_output_only_has_the_two_missing_sizes(self):
        r=subprocess.run([sys.executable,"-B",p.__file__],capture_output=True,text=True,timeout=8)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(r.stderr,"")
        self.assertEqual([x["n"] for x in json.loads(r.stdout)["new_cases"]],[8,32])
        self.assertLess(len(r.stdout.encode()),4000)


if __name__=="__main__":
    unittest.main()
