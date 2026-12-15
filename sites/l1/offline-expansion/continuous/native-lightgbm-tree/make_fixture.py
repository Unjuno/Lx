"""Generate fixed WASI model records from one digest-pinned native LightGBM dump."""
import hashlib
import json
import math
from pathlib import Path
import sys

PIN = "ec17a3d719d55d38f359e1649775cbf8e0a50d0cb916e09d72bf4fdcc4b2e32a"


def finite(x):
    if type(x) not in (int, float) or not math.isfinite(x):
        raise ValueError("expected finite numeric model value")
    return float(x).hex()


def integer(x, low, high):
    if type(x) is not int or not low <= x <= high:
        raise ValueError("out-of-scope integer")
    return str(x)


def records(tree):
    assert tree["num_leaves"] in (8, 9) and tree["num_cat"] == 0
    splits, leaves = {}, {}

    def count(n):
        return integer(n.get("leaf_count", n.get("internal_count")), 1, 10)

    def weight(n):
        x = n.get("leaf_weight", n.get("internal_weight"))
        if x <= 0:
            raise ValueError("expected a positive child weight")
        return finite(x)

    def visit(n, leaf, predecessor):
        if "leaf_index" in n:
            if n["leaf_index"] != leaf or leaf in leaves:
                raise ValueError("original leaf numbering did not match training order")
            leaves[leaf] = finite(n["leaf_value"])
            return
        i = n["split_index"]
        if type(i) is not int or not predecessor < i < 8 or i in splits:
            raise ValueError("split order is not topological/unique")
        feature = integer(n["split_feature"], 0, 1)
        if n["decision_type"] != "<=" or type(n["default_left"]) is not bool or n["missing_type"] != "NaN":
            raise ValueError("only the reviewed numeric NaN-default splits are accepted")
        left, right = n["left_child"], n["right_child"]
        parts = [str(leaf), feature, finite(n["threshold"]), count(left), count(right), weight(left), weight(right),
                 finite(n["split_gain"]), str(n["default_left"]).lower()]
        splits[i] = "{" + ", ".join(parts) + "}"
        visit(left, leaf, i)
        visit(right, i + 1, i)

    visit(tree["tree_structure"], 0, -1)
    assert sorted(splits) == list(range(tree["num_leaves"] - 1))
    assert sorted(leaves) == list(range(tree["num_leaves"]))
    return [splits[i] for i in sorted(splits)], [leaves[i] for i in sorted(leaves)]


def generate(data):
    assert hashlib.sha256(data).hexdigest() == PIN
    d = json.loads(data)
    m = d["model"]
    assert d["kind"] == "lgb" and m["objective"] == "regression" and m["num_tree_per_iteration"] == 1
    assert m["average_output"] is False and m["num_class"] == 1 and m["max_feature_idx"] == 1
    assert len(m["tree_info"]) == 2 and len(d["rows"]) == 9
    lines = ["// Generated from the exact upstream LightGBM 4.6.0 dump.", "#pragma once"]
    for i, t in enumerate(m["tree_info"]):
        assert t["tree_index"] == i
        s, l = records(t)
        lines.extend(["static const Split splits" + str(i) + "[] = {", ",\n".join("    " + row for row in s), "};",
                      "static const double leaves" + str(i) + "[] = {" + ", ".join(l) + "};"])
    lines += ["static const double query[][2] = {"]
    for row in d["rows"]:
        assert len(row) == 2
        lines.append("    {" + ", ".join("std::numeric_limits<double>::quiet_NaN()" if v is None else finite(v) for v in row) + "},")
    lines += ["};"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    sys.stdout.write(generate(Path(sys.argv[1]).read_bytes()))
