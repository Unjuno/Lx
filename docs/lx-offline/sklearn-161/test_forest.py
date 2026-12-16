"""Offline host-only controls. No WASI module is compiled or started here."""
import ast
from base64 import b64decode, b64encode
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pack_forest import validate, package
from forest_explain import arrays
from verify_forest import LEGACY, draw, verify
from verify_forest_explain import compare
from forest_fixture import fixture
import forest_job
import numpy as np
from sklearn.ensemble import RandomForestRegressor

DATA = (HERE / "forest-job.json").read_bytes()


class ForestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.job = validate(DATA)
        cls.fit = forest_job.run(cls.job)

    def test_exact_scenario(self):
        self.assertEqual(sha256(DATA).hexdigest(), LEGACY)
        self.assertEqual(self.job, fixture())
        self.assertFalse(any(q in self.job["train"] for q in self.job["queries"][16:]))
        self.assertLess(len(json.dumps(self.fit, separators=(",", ":")).encode()) + 1, 4000)
        result = verify(self.job, self.fit, legacy=True)
        self.assertLess(result["heldout_max_error"], 1e-10)
        self.assertLess(result["legacy_mean_abs_max_error"], 1e-8)

    def test_reconstruct_all_nodes(self):
        left, right, feature, threshold, weight, value = arrays(self.job, self.fit)
        x, y = self.job["train"], self.job["targets"]
        fitted = RandomForestRegressor(n_estimators=24, max_depth=5, random_state=7, n_jobs=1).fit(x, y)
        for i, estimator in enumerate(fitted.estimators_):
            t = estimator.tree_
            used = slice(0, t.node_count)
            split = np.flatnonzero(t.children_left >= 0)
            leaves = np.flatnonzero(t.children_left < 0)
            for observed, ref in ((left, t.children_left), (right, t.children_right),
                                  (weight, t.weighted_n_node_samples)):
                np.testing.assert_array_equal(observed[i, used], ref)
            np.testing.assert_array_equal(feature[i, split], t.feature[split])
            np.testing.assert_array_equal(threshold[i, split], t.threshold[split])
            np.testing.assert_allclose(value[i, leaves, 0] * 24, t.value[leaves, 0, 0],
                                       rtol=0, atol=1e-12)

    def test_rng_reference(self):
        for seed in (0, 7, 2**32-1):
            for upper in (3, 57, 128, 2**31-1):
                expected = np.random.RandomState(seed).randint(upper, size=128)
                self.assertEqual(list(draw(seed, upper, 128)), expected.tolist())

    def test_reject_bad_job(self):
        for key, value in [("seed", True), ("seed", 2**32), ("depth", 6),
                           ("trees", 0), ("trees", 25), ("queries", [[0]]),
                           ("train", [[1]]), ("targets", [1]*127 + [float("nan")]),
                           ("unwanted", "not accepted")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate(json.dumps({**self.job, key: value}).encode())
        for bad in (b'{"model":"forest","model":"forest"}', b" " * 65537):
            with self.assertRaises(ValueError):
                validate(bad)

    def test_reject_wrong_prediction_or_witness(self):
        bad = deepcopy(self.fit)
        bad["predictions"][-1] += 0.125
        with self.assertRaises(ValueError):
            verify(self.job, bad)
        raw = b64decode(self.fit["witness"])
        for variant in (raw[:-1], raw + b"\0", b"\xff" + raw[1:], raw[:1] + b"\xff" + raw[2:]):
            with self.assertRaises(ValueError):
                verify(self.job, {**self.fit, "witness": b64encode(variant)})

    def test_other_data_and_nonadditive_rejection(self):
        job = dict(model="forest", train=[[i, i % 2] for i in range(11)],
                   targets=[i**2 for i in range(11)], queries=[[1.5, 0], [6.5, 1]],
                   seed=11, depth=3, trees=4)
        fit = forest_job.run(validate(json.dumps(job).encode()))
        self.assertEqual(verify(job, fit)["predictions"], 2)
        # Additivity alone is insufficient: wrong feature assignments must fail.
        fake = dict(model="tree_shap", kernel="shap._cext.dense_tree_shap", baseline=0,
                    contributions=[[0, v] for v in fit["predictions"]])
        with self.assertRaises(ValueError):
            compare(job, fit, fake)

    def test_constant_target(self):
        job = dict(model="forest", train=[[0], [1]], targets=[2, 2], queries=[[4]], seed=0,
                   depth=1, trees=1)
        fit = forest_job.run(job)
        self.assertEqual(verify(job, fit)["splits"], 0)
        result = dict(model="tree_shap", kernel="shap._cext.dense_tree_shap",
                      baseline=2., contributions=[[0.]])
        self.assertEqual(compare(job, fit, result)["max_abs_error"], 0.)


def check_bundle(root, classical, dependencies):
    args = (classical, dependencies, DATA, root)
    raw = package(*args)
    if raw != package(*args):
        raise ValueError("not deterministic")
    path = "sklearn/ensemble/_forest.py"
    with ZipFile(BytesIO(raw)) as z:
        if z.testzip() or len(z.infolist()) != 48 or len(raw) > 256 * 1024:
            raise ValueError("wrong ZIP")
        for n in z.namelist():
            if n.endswith(".py"):
                ast.parse(z.read(n), n)
        src = (root / path).read_bytes()
        packed = z.read(path)
        for name in ("BaseForest", "ForestRegressor", "RandomForestRegressor",
                     "_parallel_build_trees", "_generate_sample_indices", "_accumulate_prediction"):
            obj = next(v for v in ast.parse(src).body if getattr(v, "name", None) == name)
            verbatim = b"".join(src.splitlines(keepends=True)[obj.lineno-1:obj.end_lineno])
            if verbatim not in packed.replace(b"            from ..metrics import r2_score\n", b""):
                raise ValueError("estimator changed: " + name)
    return {"sha256": sha256(raw).hexdigest(), "bytes": len(raw), "members": 48}


if __name__ == "__main__":
    if len(sys.argv) == 4:
        print(json.dumps(check_bundle(*(Path(arg) for arg in sys.argv[1:]))))
        sys.argv[1:] = []
    unittest.main()
