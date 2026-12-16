"""Independent model-text traversal and metrics for the LX acceptance guest."""
import base64
import csv
from hashlib import sha256
import json
import math
import struct
import zlib

BIN_TRAIN = "54a46a75fc7c39770b6768cabfdc2d6412ca09847313a79c0e82863204c481d0"
BIN_HOLDOUT = "9eb31d56fa33271f29cbad4db9bf612f0db5a15e6a3542971dadd14fe8782345"
REG_TRAIN = "edeea1d0f5666731ab73b834af203142665acacd82e4fa9715954e0d52665716"
REG_HOLDOUT = "1ec74c51fe42c11588c50adbefa907d5c7eca19a77bb8829ded85dbba9dfb885"
REG_MODEL = "8cd81da45b4705ea3bab77112494e4d77243b54eb1c0288e3485c4bf8644e6d2"
REG_SCORE = "ad4c82a874f95e51020629d2860916a118ae9b4d506a38459ade2c9ab47d8023"
REG_LEAF = "f7408b8e3a30d5aba972e6b66c5f6267784f17c24f22efc5878880881d6c3503"

def matrices(path, digest, n, features, binary=False):
    data = open(path, "rb").read()
    assert sha256(data).hexdigest() == digest
    rows = list(csv.reader(data.decode("ascii").splitlines()))
    assert len(rows) == n and all(len(row) == features + 1 for row in rows)
    x = [[float(v) if v else None for v in row[:-1]] for row in rows]
    y = [int(row[-1]) if binary else float(row[-1]) for row in rows]
    return x, y

def stable_prob(margin):
    v = math.exp(-abs(margin))
    return 1.0 / (1.0 + v) if margin >= 0 else v / (1.0 + v)

def evaluate_text(model, rows):
    """Independent mapping of serialized public tree fields, not the binding."""
    front, *blocks = model.split("\nTree=")
    objective = next(line for line in front.splitlines() if line.startswith("objective="))
    assert objective in ("objective=binary sigmoid:1", "objective=regression")
    trees = []
    for i, block in enumerate(blocks):
        first, *fields = block.split("\n\n", 1)[0].splitlines()
        assert int(first) == i
        fields = dict(line.split("=", 1) for line in fields)
        def vec(name, read):
            return tuple(map(read, fields[name].split()))
        trees.append((vec("split_feature", int), vec("threshold", float),
                      vec("decision_type", int), vec("left_child", int),
                      vec("right_child", int), vec("leaf_value", float)))
    assert trees
    scores, all_leaves, missing_visits = [], [], 0
    for row in rows:
        margin = 0.0
        leaves = []
        for indices, limits, types, left, right, values in trees:
            node = 0 if indices else -1
            while node >= 0:
                flag = types[node]
                assert flag % 2 == 0
                kind = flag // 4
                value = row[indices[node]]
                missing = value is None or math.isnan(value)
                if kind == 2 and missing:
                    missing_visits += 1
                    branch_left = bool(flag & 2)
                else:
                    value = 0.0 if missing else value
                    if kind == 1 and abs(value) <= 1e-35:
                        branch_left = bool(flag & 2)
                    else:
                        branch_left = value <= limits[node]
                node = left[node] if branch_left else right[node]
            leaf = -node - 1
            leaves.append(leaf)
            margin += values[leaf]
        all_leaves.append(leaves)
        scores.append(stable_prob(margin) if objective.startswith("objective=binary") else margin)
    return scores, all_leaves, missing_visits

def compare_text(model, rows, scores, leaves):
    oracle, leaf_reference, missing_visits = evaluate_text(model, rows)
    assert len(oracle) == len(scores) and leaf_reference == leaves
    worst = max(abs(a-b) for a,b in zip(oracle, scores))
    assert worst <= 2e-12
    return worst, missing_visits

def metrics(y, p, prior):
    positives, negatives = [], []
    tp = fp = tn = fn = 0
    for label, score in zip(y, p, strict=True):
        assert label in (0, 1) and 0.0 < score < 1.0
        if label:
            positives.append(score)
            if score >= 0.5: tp += 1
            else: fn += 1
        else:
            negatives.append(score)
            if score >= 0.5: fp += 1
            else: tn += 1
    wins = sum(2 if a > b else 1 if a == b else 0 for a in positives for b in negatives)
    auc = wins / (2 * len(positives) * len(negatives))
    loss = -math.fsum(math.log(s) if k else math.log1p(-s) for k,s in zip(y,p,strict=True))/len(y)
    baseline_loss = -math.fsum(math.log(prior) if k else math.log1p(-prior) for k in y)/len(y)
    return {"auc":auc,"accuracy":(tp+tn)/len(y),"logloss":loss,"prior_logloss":baseline_loss,"confusion":[tn,fp,fn,tp]}

def hashes(scores, leaves):
    return {"score_sha256":sha256(b"".join(struct.pack(">d",q) for q in scores)).hexdigest(),
            "leaf_sha256":sha256(bytes(q for row in leaves for q in row)).hexdigest()}

def proofs(lgb, model, rows, y):
    scores = lgb.predict(model, rows)
    leaves = lgb.predict(model, rows, pred_leaf=True)
    proof = {**hashes(scores, leaves), **metrics(y,scores,127/256),
             "gain":lgb.feature_importance(model), "splits":lgb.feature_importance(model,gain=False),
             "trees":lgb.num_trees(model)}
    assert proof["trees"] == 6 and len(leaves) == 77 and all(len(leaf) == 6 for leaf in leaves)
    return scores, leaves, proof

def original_regression(lgb, model, held):
    score = lgb.predict(model, held)
    leaf = lgb.predict(model, held, pred_leaf=True)
    h = hashes(score,leaf)
    assert h == {"score_sha256":REG_SCORE,"leaf_sha256":REG_LEAF}
    assert lgb.num_trees(model) == 8
    return h
