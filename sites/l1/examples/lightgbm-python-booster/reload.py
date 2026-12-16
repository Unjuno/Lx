"""Separate archived-LX guest reloads the exact saved numeric LightGBM model."""
import base64
import csv
import hashlib
import json
import math
import struct
import zlib

import lx_lightgbm as lgb

receipt = json.loads(open("/work/expected.json", encoding="ascii").read())
saved = open("/work/model.z85", "rb").read()
assert hashlib.sha256(saved).hexdigest() == receipt["transfer_sha256"]
unpack = zlib.decompressobj()
model = unpack.decompress(base64.b85decode(saved), 65537)
assert 0 < len(model) <= 65536 and unpack.eof and not unpack.unused_data and not unpack.unconsumed_tail
assert hashlib.sha256(model).hexdigest() == receipt["model_sha256"]
r = open("/work/penguins-heldout.csv", "rb").read()
assert hashlib.sha256(r).hexdigest() == "1ec74c51fe42c11588c50adbefa907d5c7eca19a77bb8829ded85dbba9dfb885"
held = [list(map(float, k)) for k in csv.reader(r.decode("ascii").splitlines())]
assert len(held) == 69 and all(len(row) == 4 for row in held)
held_x, held_y = [row[:3] for row in held], [row[3] for row in held]
b = lgb.model_from_string(model.decode("ascii"))
score = lgb.predict(b, held_x)
leaf = lgb.predict(b, held_x, pred_leaf=True)
assert len(score) == len(leaf) == 69 and all(len(row) == 8 for row in leaf)
proof = {"phase":"reload","trees":lgb.num_trees(b),"gain":lgb.feature_importance(b),
         "splits":lgb.feature_importance(b,gain=False),
         "score_sha256":hashlib.sha256(b"".join(struct.pack(">d",v) for v in score)).hexdigest(),
         "leaf_sha256":hashlib.sha256(bytes(i for row in leaf for i in row)).hexdigest(),
         "model_sha256":hashlib.sha256(model).hexdigest(),
         "rmse":math.sqrt(math.fsum((a-y)**2 for a,y in zip(score,held_y))/len(held))}
for key,value in proof.items():
    if key == "gain":
        # Upstream model text rounds individual float32 split gains.
        assert len(value) == len(receipt[key])
        assert all(math.isclose(a,b,rel_tol=1e-5,abs_tol=1e-8)
                   for a,b in zip(value,receipt[key]))
    elif key != "phase":
        assert value == receipt[key], key
assert lgb.model_to_string(b)  # Output is valid; exact persisted inputs and predictions are pinned above.
print(json.dumps(proof,separators=(",",":")))
