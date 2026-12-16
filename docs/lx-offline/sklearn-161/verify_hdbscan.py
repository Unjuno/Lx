"""Independently audit HDBSCAN outputs without importing hdbscan.

For two pinned cloud and ring controls, verify each membership probability
from Euclidean distances and connected components of the complete
mutual-reachability graph, not from the guest's MST or point ordering.
"""
import base64
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pack_hdbscan import distinct, validate

LEGACY = "f38ec95e4e1516185b7ea94a55219722024e04ea78ad427ac17d1e0747efe8e5"
NOISY = "f706f009bafc05e1ee5116477d944d2dd6894096a265d9d9a1d4e4116ea63b23"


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


def reference(job):
    # This reference applies ONLY to the pinned fixtures. Check the geometric
    # conditions under which cluster membership reduces to thresholds:
    # all within-cloud joins precede any cross-cloud edge and no cloud has
    # two surviving child clusters at any density level.
    x, truth = job["points"], job["truth"]
    k, minimum = job["min_samples"], job["min_cluster_size"]
    d = [[math.dist(u, v) for v in x] for u in x]
    core = [sorted(row)[k] for row in d]  # index zero is the point itself
    edges = sorted((max(core[i], core[j], d[i][j]), i, j)
                   for i in range(len(x)) for j in range(i))
    cross = min(t for t, i, j in edges if truth[i] != truth[j] and min(truth[i], truth[j]) >= 0)
    # The noise samples must detach before the split into the two groups;
    # there cannot be enough of them to become a surviving group.
    if truth.count(-1) and (truth.count(-1) >= minimum or any(
            t <= cross and (truth[i] == -1 or truth[j] == -1) for t, i, j in edges)):
        raise ValueError("noise is not isolated before the cloud split")
    output = [0.] * len(x)
    joins = []
    for group in sorted(set(truth) - {-1}):
        indices = {i for i, g in enumerate(truth) if group == g}
        parts = {i: {i} for i in indices}
        admitted = {}
        for t, i, j in edges:
            if t >= cross:
                break
            if i not in indices or j not in indices:
                continue
            a, b = parts[i], parts[j]
            if a is b:
                continue
            if min(len(a), len(b)) >= minimum:
                raise ValueError("bifurcation: single-branch probability formula not applicable")
            combined = a | b
            for point in combined:
                if len(combined) >= minimum:
                    admitted.setdefault(point, t)
                parts[point] = combined
        if len(admitted) != len(indices) or len(parts[min(indices)]) != len(indices):
            raise ValueError("cloud not separated")
        first, last = min(admitted.values()), max(admitted.values())
        joins.append(last)
        # A point departs at lambda = 1 / t; normalize by this cluster's max lambda.
        for i in indices:
            output[i] = first / admitted[i]
    return output, max(joins), cross


def verify(data, raw):
    job = validate(data)
    if not 0 < len(raw) < 4000:
        raise ValueError("invalid output size")
    res = json.loads(raw, object_pairs_hook=distinct)
    if (type(res) is not dict or set(res) != {"model", "ari", "labels", "probabilities"}
            or res["model"] != "hdbscan"):
        raise ValueError("wrong result")
    n = len(job["points"])
    labels = res["labels"]
    if type(labels) is not list or len(labels) != n or not all(type(i) is int and -1 <= i < n for i in labels):
        raise ValueError("wrong labels")
    b = base64.b64decode(res["probabilities"], validate=True)
    if len(b) != 8 * n:
        raise ValueError("wrong probability count")
    p = struct.unpack("<%dd" % n, b)
    if not all(0. <= v <= 1. and (k != -1 or v == 0.) for k, v in zip(labels, p)):
        raise ValueError("invalid membership")
    groups = set(labels) - {-1}
    if groups != set(range(len(groups))) or any(labels.count(g) < job["min_cluster_size"] for g in groups):
        raise ValueError("invalid group or size")
    if "truth" in job:
        ari = adjusted_rand(job["truth"], labels)
        if (type(res["ari"]) not in (float, int) or not math.isfinite(res["ari"])
                or abs(ari - res["ari"]) > 1e-12):
            raise ValueError("ARI mismatch")
    elif res["ari"] is not None:
        raise ValueError("unexpected label score")
    stats = dict(rows=n, clusters=len(groups), noise=labels.count(-1), ari=res["ari"],
                 probability_min=min(p), probability_max=max(p))
    if sha256(data).hexdigest() in (LEGACY, NOISY):
        truth = job["truth"]
        if (len(groups) != len(set(truth) - {-1}) or res["ari"] != 1.0 or
                any((label == -1) != (t == -1) for label, t in zip(labels, truth))):
            raise ValueError("expected partition mismatch")
        expected, within, between = reference(job)
        max_error = max(abs(a-b) for a, b in zip(p, expected))
        if max_error > 1.e-9:
            raise ValueError("membership probability mismatch")
        stats.update(max_probability_error=max_error, last_within_cloud_join=within,
                     first_cross_cloud_edge=between)
    return stats


if __name__ == "__main__":
    data, receipt = (Path(p).read_bytes() for p in sys.argv[1:])
    row = json.loads(receipt, object_pairs_hook=distinct)
    result = row["result"]
    raw = result["stdout"].encode()
    if (row["scope"] != "lx_project_hdbscan_040" or row["status"] != "COMPLETED" or
            row["hosted"] is not False or row["guest_count"] != 1 or
            row["input_sha256"] != sha256(data).hexdigest() or
            row["stdout_sha256"] != sha256(raw).hexdigest() or row["stdout_bytes"] != len(raw) or
            result["exit_code"] != 0 or result["termination"] is not None or result["stderr"] or
            row["fuel_cap"] != 650000000 or not 0 < result["fuel_used"] <= row["fuel_cap"]):
        raise SystemExit("wrong or incomplete guest")
    checked = verify(data, raw)
    if checked != row["verification"]:
        raise SystemExit("receipt checks have changed")
    print(json.dumps(checked, allow_nan=False))
