"""Validation rejects ambiguous, nonphysical or unbounded inputs before analysis."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import unittest

HERE=Path(__file__).resolve().parent
SAMPLE=(HERE/"model-bell.json").read_bytes()

class InputContract(unittest.TestCase):
    def adapter(self):
        path=HERE/"bipartite.py"
        self.assertTrue(path.is_file(),"data-only bipartite adapter not implemented")
        spec=importlib.util.spec_from_file_location("bipartite",path)
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    def test_exact_a_b_factorization_and_complex_phase(self):
        b=self.adapter()
        before="qutip" in sys.modules
        dims,rho=b.parse(SAMPLE)
        self.assertEqual(dims,[2,2])
        self.assertEqual((rho[0][3],rho[3][0]),(-.5j,.5j))
        dims,rho=b.parse((HERE/"model-qubit-qutrit.json").read_bytes())
        self.assertEqual(dims,[2,3])
        self.assertEqual(rho[1][5],-.4j)
        self.assertEqual("qutip" in sys.modules,before)
    def test_rejects_bad_shapes_dtypes_nonhermitian_and_trace(self):
        b=self.adapter()
        model=json.loads(SAMPLE)
        cases=((("dims",),[3,3]),(("dims",),[2,1]),(("dims",),[2,True]),(("dims",),[4]),
               (("dims",),[2,3]),(("dims",),[2.0,2]),(("density",0),[0,0,0]),
               (("density",0,3),[0,-.25]),(("density",0,0),.6),
               (("density",0,0),True),(("density",0,0),-1.1),(("density",0,3),[0,-.5,0]),
               (("density",0,0),"0.5"),(("density",0,3),[0,1e9]),
               (("format",),"different"),(("code",),"qutip"))
        for where,value in cases:
            t=copy.deepcopy(model)
            obj=t
            for key in where[:-1]:
                obj=obj[key]
            obj[where[-1]]=value
            with self.subTest(where=where,value=value), self.assertRaises(b.DensityError):
                b.parse(json.dumps(t).encode())
    def test_rejects_duplicate_and_nonfinite_json_and_caps_bytes(self):
        b=self.adapter()
        for raw in [b'{"density":1,"density":2}',b'{"a":Infinity}',b'{"a":NaN}',
                    b'{"a":[1e999]}',b" "*4097,b"\xff",b"",b"[]"]:
            with self.subTest(raw=raw[:16]), self.assertRaises(b.DensityError):
                b.parse(raw)
    def test_refuses_nonpositive_trace_one_hermitian_input(self):
        b=self.adapter()
        with self.assertRaisesRegex(b.DensityError,"density_not_positive"):
            b.parse((HERE/"model-invalid-psd.json").read_bytes())

if __name__=="__main__":
    unittest.main()
