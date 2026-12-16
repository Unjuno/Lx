"""Data-only RandomForestRegressor entry for the offline, metered LX forest profile."""
import base64
import json
import os
import sys
import zipfile

if __name__ == "__main__":
    if sys.platform != "wasi" or sys.path[:2] != ["/work/project.zip", "/work/dependencies.zip"]:
        raise RuntimeError("LX WASI project entry required")
    os.environ["JOBLIB_MULTIPROCESSING"] = "0"

import numpy as np
import sklearn
from sklearn.ensemble import RandomForestRegressor


def run(job):
    x = np.asarray(job["train"], dtype=np.float64)
    y = np.asarray(job["targets"], dtype=np.float64)
    model = RandomForestRegressor(n_estimators=job["trees"], max_depth=job["depth"],
                                  random_state=job["seed"], n_jobs=1).fit(x, y)
    predictions = model.predict(np.asarray(job["queries"], dtype=np.float64))
    # Preorder: 0 means leaf. A split is (left bootstrap count, feature).
    # The verifier rebuilds each split and leaf from the input and bootstrap seed.
    # No float thresholds or model predictions are used to derive the leaf values.
    witness = bytearray()
    for estimator in model.estimators_:
        tree = estimator.tree_
        left = tree.children_left.tolist()
        feature = tree.feature.tolist()
        count = tree.weighted_n_node_samples.tolist()
        for i, child in enumerate(left):
            if child == -1:
                witness.append(0)
            else:
                witness.extend((int(count[child]), feature[i]))
    return dict(model="forest", sklearn=sklearn.__version__,
                predictions=predictions.tolist(),
                witness=base64.b64encode(witness).decode("ascii"))


if __name__ == "__main__":
    if sklearn.__version__ != "1.6.1":
        raise RuntimeError("wrong scikit-learn version")
    for name in ("sklearn", "sklearn.tree._classes", "sklearn.ensemble._base", "sklearn.ensemble._forest"):
        if not sys.modules[name].__file__.startswith("/work/project.zip/"):
            raise RuntimeError("unexpected Python source")
    for name in ("_tree", "_criterion", "_splitter", "_partitioner", "_utils"):
        if sys.modules["sklearn.tree." + name].__spec__.origin != "built-in":
            raise RuntimeError("unexpected tree kernel")
    with zipfile.ZipFile("/work/project.zip") as z:
        result = run(json.loads(z.read("job.json")))
    print(json.dumps(result, separators=(",", ":"), allow_nan=False))
