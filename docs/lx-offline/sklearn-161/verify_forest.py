"""Reconstruct an LX forest from bootstrap counts, without sklearn, NumPy or SHAP.

This is a verification aid. The small path-dependent Shapley calculation is
a mathematical reference, not the shap package or a TreeExplainer receipt.
"""
import argparse
from base64 import b64decode
from hashlib import sha256
import json
import math
from pathlib import Path
import random
from struct import pack, unpack

LEGACY = "459b478adfb2e57c2e36f7fae1315184dbfb2dff165a19d20f8b1da4e210794b"


def draw(seed, n, k):
    # NumPy's legacy RandomState uses the single-seed MT19937 recurrence,
    # followed by rejection of masked unsigned values outside [0, n).
    words = [seed]
    for i in range(1, 624):
        z = words[-1]
        words.append((1812433253 * (z ^ (z >> 30)) + i) & 0xffffffff)
    rng = random.Random(0)
    rng.setstate((3, tuple(words + [624]), None))
    mask = (1 << (n - 1).bit_length()) - 1
    while k:
        v = rng.getrandbits(32) & mask
        if v < n:
            yield v
            k -= 1


def f32(x):
    return unpack("<f", pack("<f", x))[0]


def loss(x):
    mean = math.fsum(x) / len(x)
    return math.fsum((v - mean)**2 for v in x)


def forest(job, result, audit=False):
    x = [tuple(map(f32, row)) for row in job["train"]]
    y = job["targets"]
    if result["model"] != "forest":
        raise ValueError("different model")
    raw = b64decode(result["witness"], validate=True)
    if len(raw) > job["trees"] * (3 * (1 << job["depth"]) - 2):
        raise ValueError("witness too large")
    data = iter(raw)
    splits = 0

    def restore(indices, depth):
        nonlocal splits
        n = len(indices)
        left = next(data, None)
        if left is None or left >= n:
            raise ValueError("invalid bootstrap count")
        if left == 0:
            if audit and depth < job["depth"] and loss([y[i] for i in indices]) > 1e-12:
                raise ValueError("nonterminal leaf")
            return math.fsum(y[i] for i in indices) / n
        j = next(data, None)
        if j is None or j >= len(x[0]) or depth >= job["depth"]:
            raise ValueError("invalid feature/depth")
        ordered = sorted(indices, key=lambda i: x[i][j])
        a, b = x[ordered[left-1]][j], x[ordered[left]][j]
        if not a < b:
            raise ValueError("split through equal observations")
        if audit:
            # Only for the known legacy fixture: enumerate all valid partitions.
            chosen = loss([y[i] for i in ordered[:left]]) + loss([y[i] for i in ordered[left:]])
            for feature in range(len(x[0])):
                order = sorted(indices, key=lambda i: x[i][feature])
                total = math.fsum(y[i] for i in order)
                total2 = math.fsum(y[i]**2 for i in order)
                prefix = 0.
                for k in range(1, n):
                    prefix += y[order[k-1]]
                    if x[order[k]][feature] <= f32(x[order[k-1]][feature] + f32(1e-7)):
                        continue
                    risk = total2 - prefix**2/k - (total - prefix)**2/(n-k)
                    if chosen > risk + 1e-9 * max(1, total2):
                        raise ValueError("a lower-loss split exists")
        splits += 1
        threshold = a/2 + b/2
        return (j, threshold, left/n, restore(ordered[:left], depth+1),
                restore(ordered[left:], depth+1))

    trees = []
    for seed in draw(job["seed"], 2**31-1, job["trees"]):
        trees.append(restore(list(draw(seed, len(x), len(x))), 0))
    if next(data, None) is not None:
        raise ValueError("trailing witness bytes")
    return trees, splits


def eval_tree(tree, row, known):
    if type(tree) is float:
        return tree
    j, split, prob, left, right = tree
    if known & (1 << j):
        return eval_tree(left if row[j] <= split else right, row, known)
    return prob * eval_tree(left, row, known) + (1 - prob) * eval_tree(right, row, known)


def verify(job, result, legacy=False):
    trees, splits = forest(job, result, audit=legacy)
    if len(result["predictions"]) != len(job["queries"]):
        raise ValueError("prediction count")
    errors, contrib, additive = [], [], []
    for i, (row, predicted) in enumerate(zip(job["queries"], result["predictions"])):
        if type(predicted) not in (float, int) or not math.isfinite(predicted):
            raise ValueError("invalid prediction")
        q = tuple(map(f32, row))
        full = (1 << len(q)) - 1

        def score(mask):
            return math.fsum(eval_tree(t, q, mask) for t in trees) / len(trees)

        errors.append(abs(score(full) - predicted))
        if errors[-1] > 1e-10 * max(1, abs(predicted)):
            raise ValueError("independent prediction mismatch")
        if legacy and i < 16:
            if len(q) != 3:
                raise ValueError("expected 3 features")
            v = [score(s) for s in range(8)]
            phi = [math.fsum((v[s | bit] - v[s]) / (3 * math.comb(2, s.bit_count()))
                             for s in range(8) if not s & bit) for bit in (1, 2, 4)]
            contrib.append(phi)
            additive.append(abs(v[0] + math.fsum(phi) - predicted))
    stats = dict(trees=len(trees), splits=splits, predictions=len(errors),
                 max_prediction_error=max(errors), shap_package=False)
    if legacy:
        importance = [math.fsum(map(abs, v))/16 for v in zip(*contrib)]
        old = [2.452774808091262,0.01460900443477309,0.008700004797192025]
        delta = max(abs(a-b) for a, b in zip(importance, old))
        if delta > 1e-8:
            raise ValueError("legacy importance mismatch")
        if len(errors) != 24 or len(contrib) != 16 or max(additive) >= 1e-8 or (
                importance[0] <= max(importance[1:])):
            raise ValueError("legacy mathematics mismatch")
        stats.update(training_queries=16, heldout_queries=8, heldout_max_error=max(errors[16:]),
                     path_reference_mean_abs_contribution=importance, path_reference_top_feature=0,
                     legacy_mean_abs_max_error=delta,
                     path_reference_max_additivity_error=max(additive))
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path)
    parser.add_argument("terminal", type=Path)
    args = parser.parse_args()
    data = args.job.read_bytes()
    terminal = json.loads(args.terminal.read_bytes())
    if terminal["status"] != "COMPLETED" or terminal["input_sha256"] != sha256(data).hexdigest():
        raise SystemExit("wrong run or input")
    result = json.loads(terminal["result"]["stdout"])
    if result["sklearn"] != "1.6.1":
        raise SystemExit("wrong sklearn version")
    print(json.dumps(verify(json.loads(data), result, sha256(data).hexdigest() == LEGACY)))
