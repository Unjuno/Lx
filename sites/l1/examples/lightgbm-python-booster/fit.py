"""Archived-LX acceptance: direct Booster baseline, real fit, named model output."""
import base64
import csv
import hashlib
import json
import math
import struct
import sys
import zlib

import lx_lightgbm as lgb

assert lgb.__spec__.origin == "built-in"
assert "lx_lightgbm" in sys.builtin_module_names
# Existing unrelated compiled registration still works.
assert math.sqrt(81) == 9.0 and len(struct.pack(">d", 1.0)) == 8

def fmt_hash(x):
    return hashlib.sha256(b"".join(struct.pack(">d", v) for v in x)).hexdigest()

def rows(file, pin, count):
    raw = open("/work/" + file, "rb").read()
    assert hashlib.sha256(raw).hexdigest() == pin
    values = [list(map(float, r)) for r in csv.reader(raw.decode("ascii").splitlines())]
    assert len(values) == count and all(len(r) == 4 for r in values)
    return values

features = [[i, (20 if i % 2 else 10)] for i in range(8)]
predict = [[1.5, 10], [3.5, 20], [5.5, 10], [8, 20]]
for y, expected, leaves, feature, gain in [
    ([0] * 4 + [2] * 4, [0, 0, 2, 2], [[0], [0], [1], [1]], 0, 8),
    ([4, -2] * 4, [4, -2, 4, -2], [[0], [1], [0], [1]], 1, 72),
]:
    model = lgb.train(features, y)
    score = lgb.predict(model, predict)
    assert len(score) == 4 and all(abs(a - b) < 1e-12 for a, b in zip(score, expected))
    assert lgb.predict(model, predict, pred_leaf=True) == leaves
    gains = lgb.feature_importance(model)
    assert abs(gains[feature] - gain) < 1e-6 and gains[1-feature] == 0
    assert lgb.predict(lgb.reload(model), predict) == score

train = rows("penguins-train.csv", "edeea1d0f5666731ab73b834af203142665acacd82e4fa9715954e0d52665716", 273)
held = rows("penguins-heldout.csv", "1ec74c51fe42c11588c50adbefa907d5c7eca19a77bb8829ded85dbba9dfb885", 69)
train_x, train_y = [r[:3] for r in train], [r[3] for r in train]
held_x, expected = [r[:3] for r in held], [r[3] for r in held]
booster = lgb.train(train_x, train_y, num_boost_round=8, max_depth=3, learning_rate=0.3)
score = lgb.predict(booster, held_x)
leaf = lgb.predict(booster, held_x, pred_leaf=True)
gains = lgb.feature_importance(booster)
splits = lgb.feature_importance(booster, gain=False)
trees = lgb.num_trees(booster)
assert trees == 8 and len(score) == len(leaf) == 69 and all(len(i) == trees for i in leaf)
assert len(gains) == len(splits) == 3 and math.fsum(gains) > 0 and math.fsum(splits) >= 8
assert all(s == int(s) for s in splits)
baseline = math.fsum(train_y) / len(train)
mse = math.fsum((score[i] - y) ** 2 for i, y in enumerate(expected)) / len(held)
baseline_mse = math.fsum((baseline - y) ** 2 for y in expected) / len(held)
assert abs(baseline_mse - 609095.8698889898) < 1e-7
assert mse < 0.75 * baseline_mse
model = lgb.model_to_string(booster)
assert model.count("\nTree=") == trees
# Malformed envelopes must fail before any native deserialization.
for malformed in ["", model[:-2], model.replace("num_cat=0", "num_cat=1", 1),
                  model.replace("num_class=1", "num_class=2", 1),
                  model + "parser:\nrefused\n"]:
    try:
        lgb.model_from_string(malformed)
    except ValueError:
        pass
    else:
        raise AssertionError("unsupported model was accepted")
model_bytes = model.encode("ascii")
payload = base64.b85encode(zlib.compress(model_bytes, 9)).decode("ascii")
record = {"phase":"fit","parity_cases":2,"train_rows":273,"heldout_rows":69,"features":3,
          "trees":trees,"rmse":math.sqrt(mse),"mean_rmse":math.sqrt(baseline_mse),
          "gain":gains,"splits":splits,"score_sha256":fmt_hash(score),
          "leaf_sha256":hashlib.sha256(bytes(i for r in leaf for i in r)).hexdigest(),
          "model_sha256":hashlib.sha256(model_bytes).hexdigest(),"model_bytes":len(model_bytes),
          "model_z85":payload,"rejected_envelopes":5}
encoded = json.dumps(record, separators=(",", ":"))
assert len(encoded) < 3980
print(encoded)
