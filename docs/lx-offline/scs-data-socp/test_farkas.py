import json,unittest
from pathlib import Path
from fractions import Fraction as Q
from data_soc import SCHEMA, frame
from verify_farkas import verify,metrics
HERE=Path(__file__).resolve().parent
F=(HERE/"infeasible_case.json").read_bytes()
O=(HERE/"use_case.json").read_bytes()
CERT=dict(schema=SCHEMA,solver="3.2.7",status=-2,result="primal_infeasible",certificate_y=[1,1,0,0,0])
def line(o):return json.dumps(o,separators=(",",":")).encode()+b"\n"
class Tests(unittest.TestCase):
    def test_exact_witness(self):
        err,bt=metrics(F,list(map(Q,CERT["certificate_y"])))
        self.assertEqual((set(err.values()),bt),({Q(0)},Q(-1)))
        self.assertEqual(verify(F,line(CERT))["result"],"primal_infeasible")
    def test_original_feasible_output(self):
        self.assertEqual(verify(O,(HERE/"guest-01-stdout.json").read_bytes())["result"],"optimal")
    def test_wrong_witnesses(self):
        for c in [dict(CERT,status=-7),dict(CERT,status=-4),dict(CERT,status=False),dict(CERT,x=[1,2,3]),
            dict(CERT,certificate_y=[1,1,0,0]),dict(CERT,certificate_y=[1,0,0,0,0]),
            dict(CERT,certificate_y=[-1,-1,0,0,0]),dict(CERT,certificate_y=[1,1,0,1,0]),
            dict(CERT,certificate_y=[1,1,0,0,True]),dict(CERT,certificate_y=[0,0,0,0,0])]:
            with self.subTest(c=c),self.assertRaises(ValueError):verify(F,line(c))
        with self.assertRaises(ValueError):verify(O,line(CERT))
    def test_input_shape_unchanged(self):
        self.assertEqual(frame(F)[:8],frame(O)[:8]);self.assertEqual(len(frame(F)),124)
if __name__=="__main__":unittest.main(verbosity=2)
