"""Shared bounded data-only validator; no user code or external calls."""
import json
import math
import struct


def distinct(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("duplicate JSON key")
    return out


def decode(raw):
    if not 0 < len(raw) <= 65536:
        raise ValueError("numeric job must be 1–65536 bytes")
    d = json.loads(raw.decode("utf-8"), object_pairs_hook=distinct)
    if type(d) is not dict or "points" not in d or set(d) - {
            "points", "min_cluster_size", "min_samples", "truth"}:
        raise ValueError("unexpected fields")
    x = d["points"]
    if type(x) is not list or not 16 <= len(x) <= 96:
        raise ValueError("expected 16–96 rows")
    if type(x[0]) is not list or not 1 <= len(x[0]) <= 6:
        raise ValueError("expected 1–6 features")
    width = len(x[0])
    seen = set()
    for row in x:
        if type(row) is not list or len(row) != width:
            raise ValueError("ragged points")
        if any(type(v) not in (int, float) or not -10000 <= v <= 10000
               or not math.isfinite(v) for v in row):
            raise ValueError("features must be finite numbers in [-10000,10000]")
        f32 = tuple(struct.unpack("<f", struct.pack("<f", v))[0] for v in row)
        if f32 in seen:
            raise ValueError("distinct feature rows must survive float32 conversion")
        seen.add(f32)
    for name, default, lower, upper in [
        ("min_cluster_size", 10, 5, len(x)),
        ("min_samples", 4, 1, len(x) - 1),
    ]:
        v = d.setdefault(name, default)
        if type(v) is not int or not lower <= v <= upper:
            raise ValueError(name)
    if "truth" in d:
        t = d["truth"]
        if type(t) is not list or len(t) != len(x) or any(
                type(v) is not int or not -1 <= v <= 95 for v in t):
            raise ValueError("truth must have one integer label per row")
    return d
