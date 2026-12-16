"""Optional host cross-check with SHAP 0.47.2's Python reference implementation.

This is not the public shap.TreeExplainer API or a WASI result.
"""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
import tempfile
from zipfile import ZipFile

import numpy as np
import sklearn
from sklearn.ensemble import RandomForestRegressor

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from forest_job import run
from pack_forest import lx, validate
from verify_forest import LEGACY, eval_tree, f32, forest


def crosscheck(shap_src):
    original = lx.load(shap_src / "shap/explainers/pytree.py",
                       "6268bb35cdc149256de1d379e1b8eda2ac431142f822abc313e917f222c56563")
    errors = lx.load(shap_src / "shap/utils/_exceptions.py",
                     "bd582f1e9866db4bb2d35f10a699d85576e648a3a7f3038ba5678316e910ef7a")
    # The legacy type guard checked .forest, modern sklearn uses ._forest.
    patched = lx.replace_one(original, b'\n        if str(type(model)).endswith("sklearn.ensemble.forest.RandomForestRegressor',
                             b'\n        if str(type(model)).endswith("sklearn.ensemble._forest.RandomForestRegressor')
    with tempfile.TemporaryDirectory() as temp:
        path = str(Path(temp) / "reference.zip")
        with ZipFile(path, "w") as z:
            for name in ("lx_reference", "lx_reference/explainers", "lx_reference/utils"):
                z.writestr(name + "/__init__.py", b"")
            z.writestr("lx_reference/explainers/pytree.py", patched)
            z.writestr("lx_reference/utils/_exceptions.py", errors)
        sys.path.insert(0, path)
        try:
            from lx_reference.explainers.pytree import TreeExplainer
        finally:
            sys.path.pop(0)
    data = (HERE / "forest-job.json").read_bytes()
    if sha256(data).hexdigest() != LEGACY:
        raise ValueError("expected historical fixture")
    job = validate(data)
    trees, _ = forest(job, run(job))
    fit = RandomForestRegressor(n_estimators=24, max_depth=5, random_state=7, n_jobs=1)
    fit.fit(job["train"], job["targets"])
    queries = np.asarray(job["queries"][:16], dtype=np.float32)
    prediction = fit.predict(queries)
    phi = TreeExplainer(fit).shap_values(queries)
    if phi.shape != (16, 4) or not np.isfinite(phi).all():
        raise ValueError("expected three features and the bias column")
    delta = []
    for i, row in enumerate(queries):
        q = tuple(map(f32, row))
        v = [math.fsum(eval_tree(t, q, s) for t in trees) / len(trees) for s in range(8)]
        for k, bit in enumerate((1, 2, 4)):
            exact = math.fsum((v[s | bit] - v[s]) / (3 * math.comb(2, s.bit_count()))
                              for s in range(8) if not s & bit)
            delta.append(abs(phi[i, k] - exact))
    additive = float(np.max(np.abs(np.sum(phi, axis=1) - prediction)))
    if max(delta) >= 1e-8 or additive >= 1e-8:
        raise ValueError("Python SHAP and coalition enumeration disagree")
    print(json.dumps(dict(scope="host_only_modified_pytree_reference", sklearn=sklearn.__version__,
                          comparisons=len(delta), max_abs_error=float(max(delta)),
                          max_additivity_error=additive, guest_count=0, hosted=False)))


if __name__ == "__main__":
    crosscheck(Path(sys.argv[1]))
