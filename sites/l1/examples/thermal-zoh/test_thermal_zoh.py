"""Independent rational expected values for the limited ZOH operation."""
from fractions import Fraction as Q
from math import log
import json
import subprocess
import sys
import unittest

import wasi_thermal_zoh as z


class ThermalZOH(unittest.TestCase):
    def test_exact_two_modes_and_interior_sequences(self):
        a,b=z.zoh2(((-1,1),(0,-2)),(1,1),log(2))
        for got,want in zip((*a,b),((Q(1,2),Q(1,4)),(0,Q(1,4)),(Q(5,8),Q(3,8)))):
            for v,r in zip(got,want):
                self.assertAlmostEqual(v,float(r),delta=2e-13)
        result=z.thermal_fixture()
        self.assertEqual(result["observability_det"],.25)
        self.assertEqual(result["reachability_det"],-3/32)
        self.assertEqual(result["unit_hold_states"],[[.625,.375],[1.03125,.46875],[1.2578125,.4921875]])

    def test_noninvertible_a_and_two_step_composition(self):
        a,b=z.zoh2(((0,1),(0,0)),(0,1),.25)
        self.assertEqual(a,((1.0,.25),(0.0,1.0)))
        self.assertEqual(b,(.03125,.25))
        aa,bb=z.zoh2(((0,1),(0,0)),(0,1),.5)
        comp=tuple(tuple(sum(a[i][k]*a[k][j] for k in (0,1)) for j in (0,1)) for i in (0,1))
        hold=tuple(b[i]+sum(a[i][k]*b[k] for k in (0,1)) for i in (0,1))
        self.assertEqual((aa,bb),(comp,hold))

    def test_refuses_wrong_shape_forced_precision_and_nonfinite(self):
        good=((0,1),(0,0))
        for a,b,dt in ((((),()),(1,1),.5),(good,(1,),.5),(good,(True,0),.5),
                       (good,(0,1),0),(good,(0,1),1.01),(good,(0,1),float("nan")),
                       (good,(float("inf"),1),.5),(((4,0),(0,0)),(0,0),1)):
            with self.subTest(a=a,b=b,dt=dt), self.assertRaises(ValueError):
                z.zoh2(a,b,dt)

    def test_local_program_emits_one_complete_json_line(self):
        p=subprocess.run([sys.executable,"-B",z.__file__],capture_output=True,text=True,timeout=5)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertFalse(p.stderr)
        self.assertEqual(len(p.stdout.splitlines()),1)
        self.assertEqual(json.loads(p.stdout),z.thermal_fixture())


if __name__=="__main__":
    unittest.main()
