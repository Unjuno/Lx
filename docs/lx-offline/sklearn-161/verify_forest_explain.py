"""Check every emitted native SHAP value against exact coalition enumeration."""
from hashlib import sha256
import json
import math
from pathlib import Path

from pack_forest_explain import accepted
from verify_forest import LEGACY, eval_tree, f32, forest


def compare(job, fit, result, legacy=False):
    trees, _ = forest(job, fit)
    p = len(job["train"][0])
    n = min(len(job["queries"]), 16, 96 // p)
    got = result["contributions"]
    base = result["baseline"]
    if (result["model"] != "tree_shap" or result["kernel"] != "shap._cext.dense_tree_shap"
            or len(got) != n or not math.isfinite(base)):
        raise ValueError("invalid response")
    errors, additivity = [], []
    for i in range(n):
        x = tuple(map(f32, job["queries"][i]))
        if len(got[i]) != p or not all(math.isfinite(v) for v in got[i]):
            raise ValueError("invalid contributions")
        subset = [math.fsum(eval_tree(t, x, s) for t in trees) / len(trees) for s in range(1 << p)]
        if abs(subset[0] - base) >= 1e-8:
            raise ValueError("baseline differs")
        for j in range(p):
            bit = 1 << j
            exact = math.fsum((subset[s | bit] - subset[s]) / (p * math.comb(p - 1, s.bit_count()))
                              for s in range(1 << p) if not s & bit)
            errors.append(abs(got[i][j] - exact))
        additivity.append(abs(base + math.fsum(got[i]) - fit["predictions"][i]))
    if max(errors) >= 1e-8 or max(additivity) >= 1e-8:
        raise ValueError("wrong SHAP contributions or nonadditive output")
    avg = [math.fsum(map(abs, col)) / n for col in zip(*got)]
    summary = dict(shape=[n, p], max_abs_error=max(errors), max_additivity_error=max(additivity),
                   mean_abs_shap=avg, top_feature=avg.index(max(avg)), python_tree_explainer=False)
    if legacy:
        ref = [2.452774808091262, 0.01460900443477309, 0.008700004797192025]
        delta = max(abs(a-b) for a, b in zip(avg, ref))
        if (n, p) != (16, 3) or delta >= 1e-8 or summary["top_feature"] != 0:
            raise ValueError("legacy SHAP receipt mismatch")
        summary["historical_mean_abs_max_error"] = delta
    return summary


if __name__ == "__main__":
    import sys
    data, receipt, second = (Path(v).read_bytes() for v in sys.argv[1:])
    row = json.loads(second)
    output = row["result"]
    if (row["status"] != "COMPLETED" or row["scope"] != "lx_project_sklearn_161_tree_shap"
            or row["input_sha256"] != sha256(data).hexdigest()
            or row["fitted_receipt_sha256"] != sha256(receipt).hexdigest()
            or row["stdout_sha256"] != sha256(output["stdout"].encode()).hexdigest()
            or output["exit_code"] != 0 or output["termination"] is not None or output["stderr"]):
        raise SystemExit("wrong or incomplete explanation receipt")
    job, fit = accepted(data, receipt, row["wasm_sha256"])
    print(json.dumps(compare(job, fit, json.loads(output["stdout"]), sha256(data).hexdigest() == LEGACY)))
