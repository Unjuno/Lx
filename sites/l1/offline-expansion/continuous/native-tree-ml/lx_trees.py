"""Score small numeric regression dumps and explain them via SHAP's Python kernel."""
import math
import numpy as np
from tree_shap import compute_expectations, tree_shap_recursive


def require(ok, what):
    if not ok:
        raise ValueError(what)


def number(x):
    require(type(x) in (int, float) and math.isfinite(x), "expected finite number")
    return float(x)


def f32(x):
    require(abs(number(x)) <= 3.4028234663852886e38, "outside float32 range")
    return float(np.float32(x))


def _xgb(model):
    learner = model["learner"]
    p = learner["learner_model_param"]
    booster = learner["gradient_booster"]
    require(model["version"] == [3, 0, 2] and booster["name"] == "gbtree"
            and learner["objective"]["name"] == "reg:squarederror"
            and p["num_class"] == "0" and p["num_target"] == "1"
            and "c" not in learner["feature_types"], "unsupported XGBoost format")
    width = int(p["num_feature"])
    m = booster["model"]
    require(1 <= len(m["trees"]) <= 64 and m["tree_info"] == [0] * len(m["trees"]),
            "unsupported XGBoost ensemble")
    trees = []
    for t in m["trees"]:
        tp = t["tree_param"]
        n = int(tp["num_nodes"])
        require(1 <= n <= 511 and tp["size_leaf_vector"] == "1" and tp["num_deleted"] == "0"
                and int(tp["num_feature"]) == width and not t["categories"]
                and t["split_type"] == [0] * n, "unsupported XGBoost tree")
        keys = ("left_children", "right_children", "default_left", "split_indices",
                "split_conditions", "sum_hessian")
        require(all(len(t[k]) == n for k in keys), "XGBoost node count")
        tree = []
        for l, r, d, f, v, w in zip(*(t[k] for k in keys)):
            require(type(d) is int and d in (0, 1), "XGBoost missing direction")
            tree.append((l, r, l if d else r, f, f32(v), number(w)))
        trees.append(tree)
    return width, f32(float(p["base_score"])), trees


def _lgb(m, has_missing):
    require(m["version"] == "v4" and m["name"] == "tree" and m["objective"] == "regression"
            and m["num_class"] == m["num_tree_per_iteration"] == 1 and m["average_output"] is False
            and not m["pandas_categorical"] and 1 <= len(m["tree_info"]) <= 64,
            "unsupported LightGBM format")
    width = m["max_feature_idx"] + 1
    trees = []
    for t in m["tree_info"]:
        require(t["num_cat"] == 0 and 1 <= t["num_leaves"] <= 256, "unsupported LightGBM tree")
        tree = []

        def visit(node, depth):
            i = len(tree)
            require(depth <= 12 and i < 511, "LightGBM tree size")
            tree.append(None)
            if "leaf_value" in node:
                require("leaf_coeff" not in node and "split_index" not in node, "nonconstant leaf")
                tree[i] = (-1, -1, -1, -1, number(node["leaf_value"]), number(node["leaf_count"]))
            else:
                require(node["decision_type"] == "<=" and type(node["default_left"]) is bool
                        and (node["missing_type"] == "NaN"
                             or (node["missing_type"] == "None" and not has_missing)),
                        "unsupported LightGBM split or missing value")
                l = visit(node["left_child"], depth + 1)
                r = visit(node["right_child"], depth + 1)
                # The upstream SHAP kernel compares with <. Advance one binary64 ULP for <=.
                cut = math.nextafter(number(node["threshold"]), math.inf)
                tree[i] = (l, r, l if node["default_left"] else r, node["split_feature"], cut,
                           number(node["internal_count"]))
            return i

        visit(t["tree_structure"], 0)
        require(len(tree) == 2 * t["num_leaves"] - 1, "LightGBM node count")
        trees.append(tree)
    # Dumped leaf values already include shrinkage and the first tree's intercept.
    return width, 0., trees


def _validate(tree, width):
    seen = set()

    def visit(i, depth):
        require(type(i) is int and 0 <= i < len(tree) and i not in seen and depth <= 12,
                "not a bounded tree")
        seen.add(i)
        l, r, default, feature, _, weight = tree[i]
        require(type(l) is int and type(r) is int and weight > 0, "child or cover")
        if l != -1 or r != -1:
            require(type(feature) is int and 0 <= feature < width and default in (l, r), "split")
            total = visit(l, depth + 1) + visit(r, depth + 1)
            require(math.isclose(weight, total, rel_tol=1e-7), "inconsistent cover")
        return weight

    visit(0, 0)
    require(len(seen) == len(tree), "unreachable nodes")


def score_export(kind, model, rows):
    """Return per-row raw regression predictions and path-dependent SHAP values, bias last."""
    require(kind in ("xgb", "lgb") and type(rows) is list and 1 <= len(rows) <= 128,
            "kind or batch size")
    require(all(type(row) is list for row in rows), "rows must be JSON arrays")
    xgb = kind == "xgb"
    width, bias, trees = (_xgb(model) if xgb else _lgb(model, any(None in row for row in rows)))
    require(1 <= width <= 64 and all(len(row) == width for row in rows), "feature width")
    cast = f32 if xgb else number
    batch = [[None if v is None else cast(v) for v in row] for row in rows]
    pred = [bias] * len(batch)
    phi = np.zeros((len(batch), width + 1, 1))
    phi[:, -1, 0] = bias

    for tree in trees:
        _validate(tree, width)
        left, right, default, feat, cut, weight = zip(*tree)
        values = np.array(cut, dtype=float).reshape(-1, 1)
        depth = compute_expectations(left, right, weight, values, 0)
        size = (depth + 2) * (depth + 3) // 2
        for j, row in enumerate(batch):
            i = 0
            while left[i] != -1:
                v = row[feat[i]]
                i = default[i] if v is None else left[i] if v < cut[i] else right[i]
            pred[j] = cast(pred[j] + cut[i])
            phi[j, -1, 0] += values[0, 0]
            tree_shap_recursive(
                left, right, default, feat, cut, values, weight, row, [v is None for v in row],
                phi[j], 0, 0, np.zeros(size, dtype=np.int32), np.zeros(size), np.zeros(size),
                np.zeros(size), 1., 1., -1, 0, 0, 1.,
            )
    return {"score": pred, "contributions": phi[:, :, 0].tolist()}
