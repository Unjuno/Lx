"""Check four pinned tree dumps by brute-force coalitions, not TreeSHAP recursion.

Python 3.10+. No engine imports, guest calls or network access.
Usage: python3 -I -B verify_coalitions.py FIXTURES [--terminal TERMINAL.json]
Only squared-error prediction on these one/two-feature fixtures is covered.
"""
import argparse
from hashlib import sha256
from itertools import permutations
import json
import math
from pathlib import Path
import struct


PINS = {
    "xgb-interaction.json": "bbc99e55e7508e4e50a668f96e8e0b5e73ed20cfe4fde822cd3d4e0a6c18d18c",
    "xgb-legacy.json": "22681a2b5fd9e3579ffa08a17a3ba746a701759ec7aac038e3e25ca8916161ce",
    "lgb-interaction.json": "ec17a3d719d55d38f359e1649775cbf8e0a50d0cb916e09d72bf4fdcc4b2e32a",
    "lgb-legacy.json": "a02a8bfe6fb011f79b50ae05895a3b5905baf959ea5fad0d5283abbf80e94c5d"
}


def require(valid, message):
    if not valid:
        raise ValueError(message)


def f32(x):
    return struct.unpack("<f", struct.pack("<f", float(x)))[0]


def xgb_paths(tree, i=0, path=()):
    """Yield the score and all ancestor decisions for each leaf."""
    if tree["left_children"][i] < 0:
        yield path, f32(tree["split_conditions"][i])
        return
    for left in (True, False):
        j = tree["left_children" if left else "right_children"][i]
        rule = (tree["split_indices"][i], f32(tree["split_conditions"][i]),
                bool(tree["default_left"][i]), left,
                tree["sum_hessian"][j] / tree["sum_hessian"][i])
        yield from xgb_paths(tree, j, path + (rule,))


def lgb_paths(tree, path=()):
    if "leaf_value" in tree:
        yield path, tree["leaf_value"]
        return
    require(tree["decision_type"] == "<=", "expected numeric split")
    for left in (True, False):
        child = tree["left_child" if left else "right_child"]
        rule = (tree["split_feature"], tree["threshold"], tree["default_left"],
                left, child.get("internal_count", child.get("leaf_count")) / tree["internal_count"])
        yield from lgb_paths(child, path + (rule,))


def worth(row, included, base, leaves, xgb):
    """Use cover at unknown splits; null is a known, default-routed value."""
    terms = [base]
    for path, value in leaves:
        weight = 1.0
        for index, threshold, default, left, fraction in path:
            if index not in included:
                weight *= fraction
                continue
            x = row[index]
            goes_left = default if x is None else (f32(x) < threshold if xgb else x <= threshold)
            if goes_left != left:
                weight = 0.0
                break
        terms.append(value * weight)
    return math.fsum(terms)


def predict(case):
    xgb = case["kind"] == "xgb"
    if xgb:
        model = case["model"]["learner"]
        base = f32(model["learner_model_param"]["base_score"])
        trees = model["gradient_booster"]["model"]["trees"]
        leaves = [leaf for tree in trees for leaf in xgb_paths(tree)]
    else:
        base = 0.0
        trees = case["model"]["tree_info"]
        leaves = [leaf for tree in trees for leaf in lgb_paths(tree["tree_structure"])]
    for row in case["rows"]:
        n = len(row)
        values = {}
        for mask in range(1 << n):
            features = frozenset(i for i in range(n) if mask & (1 << i))
            values[features] = worth(row, features, base, leaves, xgb)
        phi = [0.0] * n
        for order in permutations(range(n)):
            seen = frozenset()
            for i in order:
                after = seen | {i}
                phi[i] += (values[after] - values[seen]) / math.factorial(n)
                seen = after
        score = values[frozenset(range(n))]
        phi.append(values[frozenset()])
        require(abs(math.fsum(phi) - score) < 1e-14, "coalition additivity")
        yield score, phi


def compare(reference, actual, tol):
    scores, contributions = [], []
    for (score, row), other, vector in zip(
        reference, actual["score"], actual["contributions"], strict=True
    ):
        scores.append(abs(score - other))
        contributions.extend(abs(a - b) for a, b in zip(row, vector, strict=True))
    require(all(x < tol for x in scores + contributions), "nonfinite value or tolerance breach")
    return {"scores": len(scores), "entries": len(contributions),
            "max_score_error": max(scores), "max_entry_error": max(contributions)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", type=Path)
    parser.add_argument("--terminal", type=Path)
    args = parser.parse_args()
    terminal = None
    if args.terminal:
        rec = json.loads(args.terminal.read_bytes())
        require(rec["exit_code"] == 0 and rec.get("termination") is None, "nonzero or trapped")
        require(rec["stderr"] == "" and rec.get("stderr_bytes", 0) == 0, "stderr")
        require(len(rec["stdout"].encode()) == rec["stdout_bytes"], "stdout size")
        require(sha256(rec["stdout"].encode()).hexdigest() == rec["stdout_sha256"], "stdout hash")
        terminal = json.loads(rec["stdout"])
        require(set(terminal) == {Path(p).stem for p in PINS}, "unexpected output keys")
    result = {}
    for filename, digest in sorted(PINS.items()):
        raw = (args.fixtures / filename).read_bytes()
        require(sha256(raw).hexdigest() == digest, "unpinned input " + filename)
        case = json.loads(raw)
        oracle = list(predict(case))
        tolerance = 1e-6 if case["kind"] == "xgb" else 1e-12
        name = Path(filename).stem
        result[name] = {"native": compare(oracle, case["reference"], tolerance)}
        if terminal is not None:
            result[name]["terminal"] = compare(oracle, terminal[name], tolerance)
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
