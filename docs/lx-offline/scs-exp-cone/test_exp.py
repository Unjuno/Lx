import json,unittest
from fractions import Fraction as Q
from verify_exp import certify,exp_interval,SCHEMA
R=dict(schema=SCHEMA,solver="3.2.7",status=1,iter=70,x=[2.718281828459045,1,1],
       s=[0,0,1,1,2.718281828459045],y=[-2.718281828459045,0,-2.718281828459045,0,1],
       pobj=2.718281828459045,dobj=2.718281828459045)
def enc(o):return json.dumps(o).encode()+b"\n"
class Tests(unittest.TestCase):
    def test_positive(self):
        self.assertEqual(certify(enc(R))["exact_optimum"],"exp(1)")
    def test_bounds(self):
        lo,hi=exp_interval(Q(1));neg_lo,neg_hi=exp_interval(Q(-1))
        self.assertGreater(lo,Q("2.7182818284590452353602874"))
        self.assertLess(hi,Q("2.7182818284590452353602875"))
        self.assertLess(hi-lo,Q(1,10**40));self.assertEqual((neg_lo,neg_hi),(1/hi,1/lo))
    def test_refusals(self):
        for o in [dict(R,status=2),dict(R,status=True),dict(R,s=[0,0,1,1,2.5]),
                  dict(R,s=[0,0,1,-1,3]),dict(R,y=[-2.7,0,-2.7,1,.2]),
                  dict(R,y=[-2.7,0,2.7,0,1]),dict(R,dobj=2.7),dict(R,x=[3,1,1])]:
            with self.subTest(o=o), self.assertRaises(ValueError):certify(enc(o))
if __name__=="__main__":unittest.main(verbosity=2)
