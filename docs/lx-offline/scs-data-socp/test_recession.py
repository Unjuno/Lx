import json,unittest
from verify_recession import verify
from data_soc import SCHEMA,frame
U="{\"schema\":\"lx.scs.user-soc.v1\",\"n\":3,\"z\":2,\"l\":0,\"q\":3,\"rows\":[{\"columns\":[1],\"values\":[1],\"b\":3},{\"columns\":[2],\"values\":[1],\"b\":4},{\"columns\":[0],\"values\":[-1],\"b\":0},{\"columns\":[1],\"values\":[-1],\"b\":0},{\"columns\":[2],\"values\":[-1],\"b\":0}],\"objective\":[-1,0,0]}\n".encode()
F="{\"schema\":\"lx.scs.user-soc.v1\",\"n\":3,\"z\":1,\"l\":1,\"q\":3,\"rows\":[{\"columns\":[1],\"values\":[1],\"b\":0},{\"columns\":[1],\"values\":[-1],\"b\":-1},{\"columns\":[0],\"values\":[-1],\"b\":0},{\"columns\":[1],\"values\":[-1],\"b\":0},{\"columns\":[2],\"values\":[-1],\"b\":0}],\"objective\":[1,0,0]}\n".encode()
A="{\"schema\":\"lx.scs.user-soc.v1\",\"n\":3,\"z\":1,\"l\":1,\"q\":3,\"rows\":[{\"columns\":[1,2],\"values\":[1,1],\"b\":3},{\"columns\":[1],\"values\":[1],\"b\":2},{\"columns\":[0],\"values\":[-1],\"b\":0},{\"columns\":[1],\"values\":[-2],\"b\":-1},{\"columns\":[2],\"values\":[-3],\"b\":1}],\"objective\":[1,0,0]}\n".encode()
ORIG="{\"schema\":\"lx.scs.user-soc.v1\",\"solver\":\"3.2.7\",\"status\":1,\"iter\":150,\"x\":[4.9999999991217461,2.0000000011397541,0.99999999885959789],\"s\":[0,0,4.9999999987739541,3.0000000037503503,3.9999999956546817],\"y\":[-2.3999999982359221,1.1999999965784967,1.0000000000134037,-0.60000000090523742,-0.79999999933782617],\"pobj\":4.9999999991217452,\"dobj\":4.9999999999833618}\n".encode()
A_X=[5,3,4]; A_S=[0,0,5,3,4]
RAY=dict(schema=SCHEMA,solver="3.2.7",status=-1,result="primal_unbounded",ray_x=[1,0,0],ray_s=[0,0,1,0,0])
DUAL=dict(schema=SCHEMA,solver="3.2.7",status=-2,result="primal_infeasible",certificate_y=[1,1,0,0,0])
def enc(o):return json.dumps(o).encode()+b"\n"
class Tests(unittest.TestCase):
    def test_exact(self):
        r=verify(U,enc(RAY),A_X,A_S)
        self.assertEqual((r["objective_direction"],set(r["metrics"].values()),len(frame(U))),("-1",{"0"},124))
    def test_anchor_and_ray_needed(self):
        for x,s in [([4,3,4],[0,0,4,3,4]),([5,3,4],[0,0,6,3,4]),([5,4,3],A_S)]:
            with self.subTest(x=x,s=s),self.assertRaises(ValueError):verify(U,enc(RAY),x,s)
        for z in [dict(RAY,status=-6),dict(RAY,status=-2),dict(RAY,ray_x=[-1,0,0]),dict(RAY,ray_x=[1,1,0]),
                  dict(RAY,ray_s=[0,0,1,2,0]),dict(RAY,ray_s=[1,0,1,0,0]),
                  dict(RAY,ray_x=[0,0,0]),dict(RAY,x=[5,3,4]),dict(RAY,ray_s=[0,0,1,0,False])]:
            with self.subTest(z=z),self.assertRaises(ValueError):verify(U,enc(z),A_X,A_S)
    def test_prior_unchanged(self):
        self.assertEqual(verify(A,ORIG,[],[])["result"],"optimal")
        self.assertEqual(verify(F,enc(DUAL),[],[])["result"],"primal_infeasible")
if __name__=="__main__":unittest.main(verbosity=2)
