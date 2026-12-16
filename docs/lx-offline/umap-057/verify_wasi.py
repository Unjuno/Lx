"""Independent graph-free observer for strict WASI composition outputs."""
import base64
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from trust_check import trustworthiness
FIXTURE = "0c7ddd9e4172bbb579c7c50350d3c2b579ff44537d39fd054d020b378f495497"


def distinct(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("duplicate output key")
    return result


def check(job, raw):
    if sha256(job).hexdigest() != FIXTURE or not 0 < len(raw) < 4000:
        raise ValueError("wrong fixture or output size")
    job = json.loads(job)
    res = json.loads(raw, object_pairs_hook=distinct)
    if (set(res) != {"shape", "edges", "labels", "ari", "embedding", "probabilities"}
            or res["shape"] != [96, 2] or type(res["edges"]) is not int or res["edges"] != 1176):
        raise ValueError("unexpected shape, graph, or result envelope")
    b64 = lambda k: base64.b64decode(res[k], validate=True)
    values = struct.unpack("<192f", b64("embedding"))
    z = list(zip(values[::2], values[1::2]))
    tw = trustworthiness(job["points"], z, k=5)
    if not tw > .90:
        raise ValueError("embedding failed the legacy trustworthiness threshold")
    p = struct.unpack("<96d", b64("probabilities"))
    if not all(math.isfinite(v) and 0 < v <= 1 for v in p):
        raise ValueError("invalid membership probability")
    labels = res["labels"]
    if (type(labels) is not list or len(labels) != 96
            or any(type(v) is not int for v in labels) or set(labels) != {0, 1, 2}):
        raise ValueError("expected three groups without noise")
    t = job["truth"]
    for i, label in enumerate(labels):
        for j in range(i):
            if (label == labels[j]) != (t[i] == t[j]):
                raise ValueError("incorrect held-out partition")
    if type(res["ari"]) not in (float, int) or res["ari"] != 1:
        raise ValueError("wrong adjusted Rand index")
    return dict(trustworthiness=tw, edges=res["edges"], pairs=4560,
                ari=1, clusters=3, noise=0, probability_min=min(p))


if __name__ == "__main__":
    print(json.dumps(check((HERE / "wasi-job.json").read_bytes(), sys.stdin.buffer.read()),
                     separators=(",", ":"), allow_nan=False))
