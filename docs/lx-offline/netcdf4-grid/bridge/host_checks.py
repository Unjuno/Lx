"""Host-only alternate shapes, geography and refusal checks."""
from base64 import b64decode, b64encode
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import runpy
import struct
import sys
import zlib

ROOT = Path(__file__).resolve().parent
map_bins = runpy.run_path(str(ROOT / "probe.py"))["map_bins"]
verify = runpy.run_path(str(ROOT / "oracle.py"))["verify"]


def alternate():
    rng = Random(3128)
    layouts = ((1,1,1,1), (1,16,1,4), (16,1,4,1), (2,2,1,1), (4,6,2,3),
               (12,15,4,3), (63,63,7,9), (64,64,16,16), (16,20,4,5))
    original = coarse = 0
    for h, w, bx, by in layouts:
        rows = [[rng.randint(-20, 20) for _ in range(w)] for _ in range(h)]
        result = map_bins(rows, bx, by, -32, 24, 0.25, 0.125)
        sums = [[0]*(w//by) for _ in range(h//bx)]
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                sums[i//bx][j//by] += value
        total = sum(map(sum, rows))
        peak = max(map(max, sums))
        r, c = next((i, j) for i, row in enumerate(sums) for j, v in enumerate(row) if v == peak)
        point = (-32+(c+0.5)*by*0.25, 24-(r+0.5)*bx*0.125)
        if not (result["map"]["pixel_sum"] == result["grid"]["total"] == total
                and result["map"]["maximum_center"] == point
                and result["grid"]["maximum"] == result["map"]["maximum"] == peak):
            raise ValueError(("aggregation mismatch", h, w))
        original += h*w
        coarse += (h//bx)*(w//by)
    return dict(layouts=len(layouts), source_cells=original, map_cells=coarse)


def invalid():
    refused = 0
    for rows, bx, by, west, north, dx, dy in [
        ([], 1, 1, 0, 10, 1, 1), ([[1]], 0, 1, 0, 10, 1, 1),
        ([[1]], True, 1, 0, 10, 1, 1), ([[False]], 1, 1, 0, 10, 1, 1),
        ([[1, 2, 3]], 1, 2, 0, 10, 1, 1), ([[1], [2], [3]], 2, 1, 0, 10, 1, 1),
        ([[1]], 1, 1, 0, 10, 0, 1), ([[1]], 1, 1, 0, 10, 1, float("nan")),
        ([[1, 2]], 1, 2, 179, 10, 1, 1), ([[1], [2]], 2, 1, 0, -89, 1, 1),
        ([[32767, 1]], 1, 2, 0, 10, 1, 1), ([[-32768, -1]], 1, 2, 0, 10, 1, 1),
        ([[2**31-1, 1]], 1, 2, 0, 10, 1, 1),
    ]:
        try:
            map_bins(rows, bx, by, west, north, dx, dy)
        except ValueError:
            refused += 1
        else:
            raise AssertionError("invalid map accepted")
    return refused


def mutations(data):
    verify(data)
    rejected = 0
    for name, key, offsets in [
        ("map", "tiff", [0, 4, 8, 206, 236, 285, 332, 353, 392]),
        ("grid", "file", [0, 28, 257, 581, 905, 913, 1016, 1020, 6168, 6172, 8760, 8794]),
    ]:
        encoded = b64decode(data[name][key], validate=True)
        blob = zlib.decompress(encoded) if name == "grid" else encoded
        for offset in offsets:
            changed = bytearray(blob)
            changed[offset] ^= 1
            candidate = deepcopy(data)
            candidate[name][key] = b64encode(zlib.compress(changed, 9) if name == "grid" else changed).decode()
            candidate[name]["sha256"] = sha256(changed).hexdigest()
            if name == "grid":
                candidate["recovered"] = candidate[name]["sha256"]
            try:
                verify(candidate)
            except (ValueError, struct.error, zlib.error, KeyError, TypeError):
                rejected += 1
            else:
                raise AssertionError("altered output accepted")
    return rejected


if __name__ == "__main__":
    print(json.dumps(dict(**alternate(), invalid=invalid(), corruptions=mutations(json.load(sys.stdin))),
                     sort_keys=True))
