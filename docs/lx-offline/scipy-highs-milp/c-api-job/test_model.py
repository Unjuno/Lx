"""Host-only regression tests. No C compiler, linker, or guest execution."""
import hashlib
import json
from pathlib import Path
import struct
import unittest
import model

HERE=Path(__file__).resolve().parent

class BoundedJobTests(unittest.TestCase):
    def test_historical_freight_vectors_remain_certified(self):
        archived=(HERE.parent/"c-api-probe"/"guest-stdout.jsonl").read_text().splitlines()
        want=("18457/21","898")
        for name,line,objective in zip(("lp","milp"),archived,want,strict=True):
            folder=HERE.parent/"lx-job"
            raw=(folder/f"freight-{name}.json").read_bytes()
            frame=model.pack(raw)
            self.assertEqual(struct.unpack_from("<4s4I",frame),(b"LXH1",60,31,120,0))
            self.assertEqual(len(frame),2856)
            self.assertEqual(frame[20:84],hashlib.sha256(raw).hexdigest().encode())
            payload=struct.iter_unpack("<IIi",frame[84+60*16+31*12:])
            self.assertEqual(sorted((r,c,v) for c,r,v in payload),
                             list(map(tuple,model.cert.load_model(raw)["entries"])))
            result=json.loads(line,parse_float=model.cert.Decimal);result["schema"]=model.VERSION
            proof=model.cert.parse(folder/f"freight-{name}.certificate.json",model.cert.MAX_PROOF_BYTES)
            verified=model.verify(raw,result,proof)
            self.assertTrue(verified["optimal"]);self.assertEqual(verified["certified_lower_bound"],objective)
            self.assertFalse(model.verify(raw,result)["optimal"])
            with self.assertRaises(ValueError):
                model.verify(raw,{**result,"objective":0},proof)

    def test_infeasibility_requires_independent_proof(self):
        p={"schema":"lx.highs.sparse.v1","objective":[0],"lower":[0],"upper":[0],"integrality":[0],
           "rows":[[1,None]],"entries":[[0,0,1]]}
        raw=json.dumps(p,separators=(",",":")).encode()
        h=hashlib.sha256(raw).hexdigest()
        got={"schema":model.VERSION,"backend":"highs.c_api","highs":"1.12.0","problem_sha256":h,
             "shape":[1,1],"nnz":1,"model_status":8,"objective":None,"x":None}
        proof={"schema":"lx.highs.certificate.v1","kind":"infeasible","problem_sha256":h,"multipliers":["1"]}
        self.assertTrue(model.verify(raw,got,proof)["infeasible"])
        self.assertFalse(model.verify(raw,got)["infeasible"])
        with self.assertRaises(ValueError):
            model.verify(raw,got,{**proof,"multipliers":["0"]})

    def test_model_rejections(self):
        for raw in (b"{}",b"x"*32769,b'{"schema":0,"schema":1}'):
            with self.assertRaises(ValueError):
                model.pack(raw)

if __name__=="__main__":
    unittest.main()
