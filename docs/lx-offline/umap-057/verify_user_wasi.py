"""Validate result semantics and compute independent quality from the witness."""
import base64
import json
import math
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from user_input import decode, distinct
from trust_check import trustworthiness


def adjusted_rand(y, labels):
    # Pair enumeration is independent of sklearn's contingency table.
    n = len(y) * (len(y) - 1) // 2
    same_true = same_pred = both = 0
    for i in range(len(y)):
        for j in range(i):
            a, b = y[i] == y[j], labels[i] == labels[j]
            same_true += a
            same_pred += b
            both += a and b
    common = 2 * same_true * same_pred
    denom = n * (same_true + same_pred) - common
    return 1. if not denom else (2 * n * both - common) / denom


def observe(raw, result, require_example=False):
    job = decode(raw)
    if not 0 < len(result) < 4000:
        raise ValueError("wrong output size")
    n = len(job["points"])
    r = json.loads(result, object_pairs_hook=distinct)
    if (type(r) is not dict or set(r) != {"shape", "edges", "labels", "ari", "embedding", "probabilities"}
            or r["shape"] != [n, 2] or type(r["edges"]) is not int or not 1 <= r["edges"] <= n * 18):
        raise ValueError("unexpected output shape")
    b64 = lambda name: base64.b64decode(r[name], validate=True)
    vals = struct.unpack("<%df" % (2*n), b64("embedding"))
    z = list(zip(vals[::2], vals[1::2]))
    quality = trustworthiness(job["points"], z, k=5)
    probs = struct.unpack("<%dd" % n, b64("probabilities"))
    labels = r["labels"]
    if type(labels) is not list or len(labels) != n or any(
            type(g) is not int or not -1 <= g < n for g in labels):
        raise ValueError("invalid labels")
    cl = set(labels) - {-1}
    if cl != set(range(len(cl))) or any(labels.count(g) < job["min_cluster_size"] for g in cl):
        raise ValueError("invalid group or size")
    if any(not math.isfinite(p) or not 0 <= p <= 1 or (g == -1 and p != 0)
           for p,g in zip(probs,labels)):
        raise ValueError("bad membership strength")
    truth = job.get("truth")
    ari, mismatches = None, None
    if truth is not None:
        ari = adjusted_rand(truth, labels)
        if type(r["ari"]) not in (float, int) or not math.isfinite(r["ari"]) or abs(ari-r["ari"]) > 1e-12:
            raise ValueError("independent ARI mismatch")
        mismatches = sum((labels[i]==labels[j]) != (truth[i]==truth[j])
                         for i in range(n) for j in range(i))
    elif r["ari"] is not None:
        raise ValueError("ARI supplied without labels")
    noise = labels.count(-1)
    if require_example and not (n == 60 and quality > .90 and len(cl)==3 and noise==0
                                and ari==1 and mismatches==0):
        raise ValueError("example failed quality acceptance")
    return dict(rows=n, trustworthiness=quality, edges=r["edges"], ari=ari,
                clusters=len(cl), noise=noise, pair_mismatches=mismatches,
                probability_min=min(probs))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[0] == "--input-b64":
        raw = base64.b64decode(args[1], validate=True)
        fixture = args[2:] == ["--example"]
    else:
        raw = Path(args[0]).read_bytes()
        fixture = args[1:] == ["--example"]
    print(json.dumps(observe(raw,sys.stdin.buffer.read(),fixture),
                     separators=(",",":"),allow_nan=False))
