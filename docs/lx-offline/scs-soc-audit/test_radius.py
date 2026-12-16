import json,unittest
from verify_radius import certify
BASE=dict(schema="lx.scs.soc.radius.v1",solver="3.2.7",status=1,iter=35,x=[5,3,4],s=[0,0,5,3,4],y=[-.6,-.8,1,-.6,-.8],pobj=5,dobj=5)
def wire(x):return json.dumps(x).encode()+b"\n"
class Tests(unittest.TestCase):
    def test_exact(self):
        r=certify(wire(BASE));self.assertEqual(set(r["metrics"].values()),{"0"})
    def test_faults(self):
        for r in [dict(BASE,status=2),dict(BASE,status=True),dict(BASE,solver="unknown"),
                  dict(BASE,x=[4,3,4],s=[0,0,4,3,4],pobj=4),
                  dict(BASE,s=[0,0,5,4,4]),dict(BASE,y=[-.6,-.8,1,.6,.8]),
                  dict(BASE,y=[-.6,-.8,.5,-.6,-.8]),dict(BASE,dobj=4),
                  dict(BASE,s=[.1,0,5,3,4]),dict(BASE,x=[5,3,float("nan")])]:
            with self.subTest(r=r),self.assertRaises(ValueError):certify(wire(r))
if __name__=="__main__":unittest.main(verbosity=2)
