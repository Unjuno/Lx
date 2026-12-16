#!/usr/bin/env python3
"""Independent exact-stump oracle; no LightGBM/NumPy, no native wheel."""
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import json

def load(path, columns):
    raw = path.read_bytes()
    rows = raw.decode("ascii").strip().splitlines()
    n, d, *rounds = list(map(int, rows[0].split()))
    assert rounds == ([1] if columns == "train" else [])
    data = [tuple(map(Fraction, line.split())) for line in rows[1:]]
    assert n == len(data) and d == 2
    assert all(len(row) == d + (columns == "train") for row in data)
    return data, sha256(raw).hexdigest()

def mean(values):
    return sum(values) / len(values)

def loss(values):
    center = mean(values)
    return sum((v - center) ** 2 for v in values)

def fit(data, query):
    baseline = loss([r[-1] for r in data])
    trials = []
    for col in range(2):
        values = sorted({r[col] for r in data})
        for low, high in zip(values, values[1:]):
            cut = (low + high) / 2
            l = [r[-1] for r in data if r[col] <= cut]
            r = [r[-1] for r in data if r[col] > cut]
            trials.append((baseline - loss(l) - loss(r), col, cut, mean(l), mean(r)))
    trials.sort(reverse=True)
    gain, feature, cut, left, right = trials[0]
    assert gain > trials[1][0] and gain > 0
    return {"gain":float(gain),"feature":feature,"cut":float(cut),
            "scores":[float(left if r[feature] <= cut else right) for r in query],
            "leaf_indices":[int(r[feature] > cut) for r in query],
            "trees":1}

def main():
    folder = Path(__file__).resolve().parent
    cases = {}
    query, query_sha = load(folder / "predict.tsv", "predict")
    for axis in (0, 1):
        name = f"train-split-x{axis}.tsv"
        data, train_sha = load(folder / name, "train")
        cases[name] = {**fit(data, query), "train_sha256":train_sha}
        assert cases[name]["feature"] == axis
    assert cases["train-split-x0.tsv"]["scores"] != cases["train-split-x1.tsv"]["scores"]
    print(json.dumps({"query_sha256":query_sha,"cases":cases}, indent=2))

if __name__ == "__main__":
    main()
