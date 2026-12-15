"""Read-only input: only the exports and query features, never reference scores."""
import json
import sys

sys.path.insert(0, "/work")
from lx_trees import score_export

result = {}
for name in ["xgb-legacy", "xgb-interaction", "lgb-legacy", "lgb-interaction"]:
    with open("/work/" + name + ".json") as source:
        case = json.load(source)
    result[name] = score_export(**case)
print(json.dumps(result, allow_nan=False, separators=(",", ":"), sort_keys=True))
