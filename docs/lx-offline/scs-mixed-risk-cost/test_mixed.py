import json,unittest
from fractions import Fraction as Q
from verify_mixed import certify,metrics,SCHEMA
R=dict(schema=SCHEMA,solver="3.2.7",status=1,iter=100,x=[1,5,1,1],s=[0,0,5,3,4,0,1,1],y=[-3.2,.4,1,-.6,-.8,-1,-1,1],pobj=6,dobj=6)
def enc(o):return json.dumps(o).encode()+b"\n"
class Tests(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(set(certify(enc(R))["metrics"].values()),{"0"})
    def test_active_cap_analytic(self):
        x,s,y=([Q(str(v)) for v in R[k]] for k in ("x","s","y"))
        self.assertEqual(y[1],Q(2,5))
        self.assertEqual(max(metrics(x,s,y,6,6).values()),0)
    def test_refuse(self):
        for r in [dict(R,status=2),dict(R,status=True),dict(R,x=[1,4,1,1]),
                  dict(R,s=[0,0,4,3,4,0,1,1]),dict(R,s=[0,0,5,3,4,0,1,.9]),
                  dict(R,y=[-3.2,-.4,1,-.6,-.8,-1,-1,1]),
                  dict(R,y=[-3.2,.4,1,.6,-.8,-1,-1,1]),
                  dict(R,y=[-3.2,.4,1,-.6,-.8,-1,1,1]),
                  dict(R,dobj=5.9),dict(R,s=R["s"][:5])]:
            with self.subTest(r=r),self.assertRaises(ValueError):certify(enc(r))
if __name__=="__main__":unittest.main(verbosity=2)
