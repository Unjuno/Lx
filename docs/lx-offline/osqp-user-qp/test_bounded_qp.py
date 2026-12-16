import json,unittest
from bounded_qp import parse,frame,certify,SCHEMA
def enc(o):
    return json.dumps(o).encode()
A=dict(schema=SCHEMA,p_diag=[2,4,6],q=[4,-8,-18],lower=[0,0,0],upper=[10,10,10],budget=4)
B=dict(A,p_diag=[2,4],q=[-7,2],lower=[0,0],upper=[1,4],budget=2)
def result(x,y,v):
    return dict(schema=SCHEMA,osqp="1.0.0",status=1,iter=75,x=x,dual=y,value=v)
R=result([0,1.4,2.6],[2.4,-6.4,0,0],-33.8)
S=result([1,1],[-6,11,0],-2)
class Tests(unittest.TestCase):
    def test_two_cases(self):
        for a,r,goal in [(A,R,"-169/5"),(B,S,"-2")]:
            c=certify(enc(a),enc(r)+b"\n")
            self.assertEqual(c["objective"],goal)
            self.assertEqual(c["dual_bound"],goal)
    def test_frame(self):
        f=frame(enc(A))
        self.assertEqual(len(f),64)
        self.assertEqual(f[:16],b"LXOSQP1\0\x03\0\0\0\x04\0\0\0")
    def test_unsupported(self):
        for bad in [dict(A,p=[[2,1],[1,2]]),dict(A,p_diag=[2,4,0]),dict(A,p_diag=[2,4,-1]),
                    dict(A,q=[True,2,3]),dict(A,lower=[0,0]),dict(A,budget=0),dict(A,upper=[0,1,2]),
                    dict(A,q=[1,2,300]),dict(A,q=[1.0,2,3]),b'{"budget":4,"budget":5}']:
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                parse(bad if isinstance(bad,bytes) else enc(bad))
    def test_bad_output(self):
        for bad in [dict(R,dual=[2.4,6.4,0,0]),dict(R,value=-32.8),dict(R,x=[0,2,2]),dict(R,status=False)]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                certify(enc(A),enc(bad)+b"\n")
if __name__=="__main__":
    unittest.main(verbosity=2)
