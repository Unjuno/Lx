import json,unittest
from fractions import Fraction as Q
from verify_power import certify,power_gap,SCHEMA
R=dict(schema=SCHEMA,solver="3.2.7",status=1,iter=40,x=[8,1,16],s=[0,0,1,16,8],y=[2,.375,2,.375,-1],pobj=-8,dobj=-8)
def enc(o):return json.dumps(o).encode()+b"\n"
class Tests(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(set(certify(enc(R))["metrics"].values()),{"0"})
    def test_dual_scaling(self):
        self.assertEqual(power_gap(Q(4)*2,Q(4,3)*Q(3,8),Q(-1)),0)
        self.assertGreater(power_gap(Q(2),Q(3,8),Q(-1)),0)
    def test_refuse(self):
        for a in [dict(R,status=2),dict(R,status=True),dict(R,s=[0,0,1,16,9]),
                  dict(R,s=[0,0,-1,16,8]),dict(R,y=[2,.375,2,.375,1]),
                  dict(R,y=[2,.375,.02,.375,-1]),dict(R,pobj=-7),dict(R,x=[8,1,15])]:
            with self.subTest(a=a), self.assertRaises(ValueError):certify(enc(a))
if __name__=="__main__":unittest.main(verbosity=2)
