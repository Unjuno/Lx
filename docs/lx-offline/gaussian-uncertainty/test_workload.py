import json
import math
import pathlib
import unittest
from decimal import Decimal


class RiskTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(pathlib.Path(__file__).with_name("workload.py").exists(),
                        "Gaussian uncertainty workflow not implemented")
        from workload import read_workload, solve
        from verify_workload import check_results
        self.read, self.solve, self.verify = read_workload, solve, check_results

    def dataset(self, rho=0, a=1, b=2):
        return json.dumps({"schema":1,"cases":[{"id":"risk","a":a,"b":b,"rho":rho}]}).encode()

    def test_independent_lower_tail(self):
        cases = self.read(self.dataset())
        result = self.solve(cases)
        p = 0.25 * math.erfc(1/math.sqrt(2)) * math.erfc(2/math.sqrt(2))
        self.assertAlmostEqual(result["cases"][0]["joint_probability"] / p, 1, 12)
        self.assertEqual(len(self.verify(cases, result)["cases"]), 1)

    def test_orthant_identity(self):
        case = self.read(self.dataset(0.75,0,0))
        result = self.solve(case)["cases"][0]
        self.assertAlmostEqual(result["joint_probability"], 0.25+math.asin(0.75)/(2*math.pi), 12)
        self.assertAlmostEqual(result["either_probability"], 1-result["joint_probability"], 12)

    def test_rare_and_order(self):
        def solve(a,b,rho):
            return self.solve(self.read(self.dataset(rho,a,b)))["cases"][0]
        ra=solve(5,5,-0.9)
        self.assertGreater(ra["joint_probability"], 0)
        self.assertLess(ra["log_joint_probability"], -200)
        rare_case=self.read(self.dataset(-0.9,5,5))
        self.assertLess(float(self.verify(rare_case,self.solve(rare_case))["cases"][0]["relative_joint_error"]),2e-9)
        self.assertAlmostEqual(solve(4.75,0.25,0.9)["log_joint_probability"],
                               solve(0.25,4.75,0.9)["log_joint_probability"], 10)
        self.assertGreater(solve(2,3,0.65)["joint_probability"],solve(2,3,-0.65)["joint_probability"])

    def test_near_zero_threshold_oracle(self):
        cases = self.read(self.dataset(0,1e-16,1e-12))
        cert = self.verify(cases, self.solve(cases))
        self.assertLess(float(cert["cases"][0]["relative_joint_error"]), 2e-9)

    def test_oracle_rejects_manipulated_result(self):
        cases = self.read(self.dataset(-0.65))
        result = self.solve(cases)
        result["cases"][0]["joint_probability"] *= 1.002
        with self.assertRaises(ValueError):
            self.verify(cases, result)

    def test_input_rejections(self):
        bad=[self.dataset(True),self.dataset(0.91),self.dataset(-0.91),self.dataset(0,-1,1),
             self.dataset(0,5.01,1),self.dataset(float("nan")), b'{"schema":1,"cases":[]}',
             b'{"schema":1,"schema":1,"cases":[{"id":"x","a":0,"b":0,"rho":0}]}',
             b'{"schema":1,"cases":[{"id":"x","a":1e-100000,"b":1,"rho":0}]}']
        for b in bad:
            with self.subTest(b=b),self.assertRaises(ValueError):
                self.read(b)
        self.assertEqual(self.read(self.dataset(0.25))[0]["rho"],Decimal("0.25"))


if __name__ == "__main__":
    unittest.main()
