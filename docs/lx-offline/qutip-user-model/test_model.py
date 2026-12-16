"""Public validation boundary; run without any QuTiP package."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
OPEN = (HERE / "model-open.json").read_bytes()
CLOSED = (HERE / "model-closed.json").read_bytes()

class ModelContract(unittest.TestCase):
    def load_api(self):
        import importlib.util
        path = HERE / "user_model.py"
        self.assertTrue(path.is_file(), "the data-only model adapter has not been implemented")
        spec = importlib.util.spec_from_file_location("user_model", path)
        api = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(api)
        return api

    def test_open_and_closed_models_parse_without_loading_qutip(self):
        api = self.load_api()
        before = "qutip" in sys.modules
        m = api.parse_model(OPEN)
        u = api.parse_model(CLOSED)
        self.assertEqual(m["initial"][1][0][1], 0.2 + 0.1j)
        self.assertEqual(m["hamiltonian"][0][0], -0.4)
        self.assertEqual(m["drives"][0][1], [0, 0.5, 1.5, 2])
        self.assertEqual(u["initial"], ("ket", [1+0j,0j,0j]))
        self.assertEqual(list(u["observables"]), ["first","second","third","signed_overlap"])
        self.assertEqual(u["density_at"], [0, 2, 4])
        self.assertEqual("qutip" in sys.modules, before)

    def test_rejects_ambiguous_or_non_data_input_before_loading_qutip(self):
        api = self.load_api()
        for raw in [b'{"times":1,"times":2}', b'{"x":NaN}', b'{"x":Infinity}',
                    b'{"x":' + b"["*1500 + b"0" + b"]"*1500 + b"}",
                    b" " * 8193, b"", b"\xff", b'[]',
                    b'{"format":"lx-qutip-model-v1","eval":"X"}']:
            with self.subTest(raw=raw[:20]), self.assertRaises(api.ModelError):
                api.parse_model(raw)

    def test_invalid_matrices_drive_grids_and_density_selection_are_refused(self):
        api = self.load_api()
        raw = json.loads(OPEN)
        cases = (
            (("times",), [0,0,1]), (("times",), [0,True]), (("times",), [0,17]),
            (("hamiltonian",), [[0,1],[0,0]]), (("hamiltonian",), [[5,0],[0,0]]),
            (("initial","density"), [[0.4,[0.2,0.1]],[[0.2,0.1],0.6]]),
            (("initial","density"), [[0.2,0],[0,0.7]]),
            (("initial",), {"ket":[1,1]}), (("initial",), {"ket":[1,0],"density":[[1,0],[0,0]]}),
            (("drives",0,"times"), [0.01,.5,1.5,2]),
            (("drives",0,"times"), [0,.5,1.5,1.9]),
            (("drives",0,"values"), [0,1]), (("drives",0,"expression"), "sin(t)"),
            (("collapse",), [[[0,0,0]]]), (("density_at",), [0,0]), (("density_at",), [4,0]),
            (("density_at",), [5]), (("density_at",), [True]), (("density_at",), []),
            (("observables","bad name"), [[1,0],[0,1]]),
            (("observables","excited"), [[0,[0,1]],[0,0]]),
        )
        for keys, value in cases:
            obj = copy.deepcopy(raw)
            here = obj
            for key in keys[:-1]:
                here = here[key]
            here[keys[-1]] = value
            with self.subTest(keys=keys,value=value), self.assertRaises(api.ModelError):
                api.parse_model(json.dumps(obj).encode())

    def test_shape_contract_has_a_guaranteed_stdout_budget(self):
        api = self.load_api()
        obj = json.loads(CLOSED)
        obj["times"] = list(range(12))
        obj["drives"] = []
        obj["density_at"] = list(range(6))
        with self.assertRaisesRegex(api.ModelError,"density_budget"):
            api.parse_model(json.dumps(obj).encode())
        obj["density_at"].pop()
        self.assertEqual(api.parse_model(json.dumps(obj).encode())["density_at"], list(range(5)))

    def test_initial_density_negative_eigenvalue_is_refused(self):
        api = self.load_api()
        obj = json.loads(OPEN)
        # Hermitian and trace one, but |coherence|>sqrt(.4*.6); not a state.
        obj["initial"]["density"] = [[.4,.7],[.7,.6]]
        with self.assertRaisesRegex(api.ModelError,"initial_not_positive"):
            api.parse_model(json.dumps(obj).encode())

if __name__ == "__main__":
    unittest.main()
