"""Independent Linux host oracle from the exact LightGBM 4.6.0 wheel; not part of LX."""
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import numpy as np
import lightgbm as lgb

assert lgb.__version__ == "4.6.0"
d = json.loads(Path(sys.argv[2]).read_text())
X = np.array([[i, j] for i in range(4) for j in (0, 1)] + [[np.nan, 0], [3, np.nan]], dtype=float)
y = np.array([0, -2, 0, -1, 1, 3, 4, 5, -2, 5], dtype=float)
q = np.array(d["rows"], dtype=float)
opts = dict(objective="regression", verbosity=-1, num_threads=1, min_data_in_leaf=1, min_data_in_bin=1)
m = lgb.train(opts, lgb.Dataset(X, label=y), num_boost_round=2)
assert m.dump_model() == d["model"], "host model regenerated but did not match pinned dump"
a = m.predict(q, num_threads=1)
assert np.array_equal(np.array(d["reference"]["score"]), a)
leaf = m.predict(q, pred_leaf=True, num_threads=1).tolist()
print(json.dumps({"scope":"host-native oracle only","lightgbm":lgb.__version__,"numpy":np.__version__,
                  "rows":[{"leaf":ids,"score":s} for ids,s in zip(leaf,a.tolist(),strict=True)]}, separators=(",",":")))
