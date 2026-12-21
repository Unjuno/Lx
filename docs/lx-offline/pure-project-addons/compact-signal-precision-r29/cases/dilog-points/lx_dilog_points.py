"""Dilogarithm at three fixed real rational points, with an explicit decimal contract."""
from hashlib import sha256
import json
import os

POINTS = [(-1, 2), (1, 4), (1, 2)]
DIGITS = 50
WORK_DPS = 85
INPUT = "/work/input-dilog-points.bin"
OUTPUT = "dilog-summary"
CAP = 1024

def parse_input(raw):
    if not 0 < len(raw) <= CAP:
        raise ValueError("bounded named input required")
    def pairs(items):
        out = dict(items)
        if len(out) != len(items):
            raise ValueError("duplicate input field")
        return out
    data = json.loads(raw.decode("utf-8", errors="strict"), object_pairs_hook=pairs)
    if type(data) is not dict or set(data) != {"schema", "decimal_places", "points"}:
        raise ValueError("unexpected input fields")
    if data["schema"] != "lx.dilog.fixed-input/v1" or type(data["decimal_places"]) is not int or data["decimal_places"] != DIGITS:
        raise ValueError("unexpected fixed precision contract")
    rows = data["points"]
    if type(rows) is not list or len(rows) != 3:
        raise ValueError("three fixed rationals required")
    for row in rows:
        if type(row) is not list or len(row) != 2 or any(type(t) is not int for t in row):
            raise ValueError("point must be an integer pair")
    pts = [tuple(row) for row in rows]
    if pts != POINTS:
        raise ValueError("not the fixed rational experiment")
    return pts

def decimal_50(value, mp):
    scale = 10**DIGITS
    scaled = abs(value) * mp.mpf(scale)
    low = int(mp.floor(scaled))
    rest = scaled - low
    half = mp.mpf(1) / 2
    if rest > half or (rest == half and low % 2 == 1):
        low += 1
    whole, fractional = divmod(low, scale)
    sign = "-" if value < 0 and low else ""
    return f"{sign}{whole}.{fractional:0{DIGITS}d}"

def evaluate(raw):
    points = parse_input(raw)
    import mpmath
    from mpmath import mp
    if mpmath.__version__ != "1.3.0":
        raise ValueError("unexpected pinned mpmath version")
    out = []
    with mp.workdps(WORK_DPS):
        for n, d in points:
            value = mp.polylog(2, mp.mpf(n) / mp.mpf(d))
            if not isinstance(value, mp.mpf) or not mp.isfinite(value):
                raise ValueError("expected finite real dilogarithm")
            out.append({"x": [n, d], "value": decimal_50(value, mp)})
    result = {"schema": "lx.dilog.fixed-result/v1", "input_sha256": sha256(raw).hexdigest(),
              "decimal_places": DIGITS, "rounding": "half-even", "function": "Li_2",
              "work_dps": WORK_DPS, "mpmath": mpmath.__version__, "values": out}
    data = (json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")
    if not 0 < len(data) <= CAP:
        raise ValueError("bounded output required")
    return data

def main():
    outputs = json.loads(os.environ.get("L1_OUTPUT_FDS", "null"))
    if type(outputs) is not dict or set(outputs) != {OUTPUT} or type(outputs[OUTPUT]) is not int or not 3 <= outputs[OUTPUT] < 2**31:
        raise ValueError("exact named descriptor required")
    with open(INPUT, "rb") as source:
        result = evaluate(source.read(CAP + 1))
    pending = memoryview(result)
    while pending:
        sent = os.write(outputs[OUTPUT], pending)
        if not 0 < sent <= len(pending):
            raise ValueError("short named output write")
        pending = pending[sent:]

if __name__ == "__main__":
    main()
