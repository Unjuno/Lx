import copy
import json
from pathlib import Path
import unittest


class FitTests(unittest.TestCase):
    def setUp(self):
        home=Path(__file__).parent
        self.raw=(home/"example.json").read_bytes()
        self.assertTrue((home/"workload.py").exists(),"LX nonlinear fitting not implemented")
        from workload import read_workload,solve
        from verify_workload import check_results
        self.read,self.solve,self.verify=read_workload,solve,check_results

    def test_scientific_fit_and_profile(self):
        cases=self.read(self.raw)
        answer=self.solve(cases)
        row=answer["cases"][0]
        self.assertEqual(row["state"],"ok",row)
        self.assertAlmostEqual(row["parameters"]["decay_rate"],0.42,delta=.04)
        L,H=row["profile95_rate"]
        self.assertLess(L,row["parameters"]["decay_rate"])
        self.assertLess(row["parameters"]["decay_rate"],H)
        self.assertLess(row["local_standard_errors"]["decay_rate"],0.06)
        self.assertEqual(len(row["residuals"]),len(cases[0]["observations"]))
        self.assertEqual(len(self.verify(cases,answer)["cases"]),1)

    def test_bounds_and_flat_are_explicit(self):
        p=json.loads(self.raw)
        p["cases"][0]["decay_span_bounds"]=[.08,.2]
        row=self.solve(self.read(json.dumps(p).encode()))["cases"][0]
        self.assertEqual(row["state"],"failed",row)
        self.assertNotIn("parameters",row)
        p=json.loads(self.raw)
        for observation in p["cases"][0]["observations"]: observation[1]=12
        row=self.solve(self.read(json.dumps(p).encode()))["cases"][0]
        self.assertEqual(row["state"],"failed",row)
        self.assertNotIn("parameters",row)

    def test_invalid_measurements_rejected(self):
        p=json.loads(self.raw)
        for key,value in [("duplicate",0),("zero-sigma",0),("infinite",float("inf"))]:
            q=copy.deepcopy(p)
            obs=q["cases"][0]["observations"]
            if key=="duplicate": obs[1][0]=obs[0][0]
            if key=="zero-sigma": obs[1][2]=value
            if key=="infinite": obs[1][1]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                self.read(json.dumps(q).encode())

    def test_noise_scale_and_time_origin(self):
        p=json.loads(self.raw)
        fit=self.solve(self.read(self.raw))["cases"][0]
        for q in p["cases"][0]["observations"]:
            q[0]+=999980
            q[2]*=2
        other=self.solve(self.read(json.dumps(p).encode()))["cases"][0]
        self.assertAlmostEqual(fit["parameters"]["decay_rate"],other["parameters"]["decay_rate"],12)
        self.assertAlmostEqual(2*fit["local_standard_errors"]["decay_rate"],other["local_standard_errors"]["decay_rate"],12)
        self.assertAlmostEqual(fit["chi2"]/4,other["chi2"],12)

    def test_tampered_residual_refused(self):
        cases=self.read(self.raw)
        answer=self.solve(cases)
        answer["cases"][0]["residuals"][2]+=0.001
        with self.assertRaises(ValueError):
            self.verify(cases,answer)


if __name__=="__main__":
    unittest.main()
