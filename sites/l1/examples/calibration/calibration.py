"""L1 two-stage pressure calibration: append fit() OR predict() to exact code."""
from fractions import Fraction as Q
from hashlib import sha256
import json
import math
import os
import struct

TRAIN = "7dd850835b61380de500f761ce4f8dc58df1743a6b2f75b1b397e44199228234"
BLIND = "606069d795b50a51920b4b8195944b702d20610f9eacb0c2c103c510179b8997"
MAGIC = b"LXOLS1\0\0"
MOMENTS = struct.Struct(">8s10q")  # n, sx, sy, sxx, sxy, syy, xmin, xmax, xscale, yscale
MAX_TEXT = 2048
SCHEMA = "lx.pressure-calibration/ols-v1"
T_975_DF10 = 2.228138851986274
HEADER = "pressure_mkpa,signal_mv"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(blob):
    return sha256(blob).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def read_named(name, limit):
    with open("/work/input-" + name + ".bin", "rb") as file:
        data = file.read(limit+1)
    need(0 < len(data) <= limit, "input size: " + name)
    return data


def emit(name, data):
    fd = json.loads(os.environ["L1_OUTPUT_FDS"])[name]
    need(type(fd) is int and fd >= 3, "output descriptor")
    need(os.write(fd, data) == len(data), "short write: " + name)


def check_section(raw, expected_sha, n):
    need(digest(raw) == expected_sha, "input content identity")
    rows = raw.decode("ascii").splitlines()
    need(len(rows) == n+1 and rows[0] == HEADER, "CSV schema")
    xy=[]
    for line in rows[1:]:
        row = line.split(",")
        need(len(row) == 2 and all(0 < len(v) <= 5 and v.isascii() and v.isdigit() for v in row),
             "CSV coordinates")
        x, y = map(int, row)
        need(x <= 10000 and y <= 20000, "coordinate bounds")
        xy.append((x, y))
    return xy


def fit():
    raw = read_named("measurements", MAX_TEXT)
    points = check_section(raw, TRAIN, 12)
    n = len(points)
    sx = sum(x for x, y in points)
    sy = sum(y for x, y in points)
    sxx = sum(x*x for x, y in points)
    sxy = sum(x*y for x, y in points)
    syy = sum(y*y for x, y in points)
    xmin = min(x for x, y in points)
    xmax = max(x for x, y in points)
    det = n*sxx - sx*sx
    need(det > 0, "unidentifiable gain")
    gain = Q(n*sxy - sx*sy, det)
    intercept = (sy - gain*sx) / n
    rss = syy - intercept*sy - gain*sxy
    need(rss > 0, "zero or invalid residual variance")
    moments = MOMENTS.pack(MAGIC, n, sx, sy, sxx, sxy, syy, xmin, xmax, 1000, 1000)
    record = {
        "schema": SCHEMA, "measurements_sha256": TRAIN, "moments_sha256": digest(moments),
        "df": n-2, "intercept_mv": str(intercept), "gain_mv_per_mkpa": str(gain),
        "rss_mv2": str(rss),
    }
    model = encode(record)
    emit("moments", moments)
    emit("fit", model)
    print(json.dumps({"fit_sha256": digest(model), "moments_sha256": digest(moments),
                      "samples": n, "task": "fit"}, sort_keys=True, separators=(",", ":")))


def unique(pairs):
    out = dict(pairs)
    need(len(out) == len(pairs), "duplicate field")
    return out


def rational(value):
    need(type(value) is str and 0 < len(value) <= 48, "invalid coefficient")
    q = Q(value)
    need(str(q) == value, "coefficient representation")
    return q


def predict():
    packed = read_named("moments", MOMENTS.size)
    model = read_named("fit", MAX_TEXT)
    need(len(packed) == MOMENTS.size, "moments framing")
    magic, n, sx, sy, sxx, sxy, syy, xmin, xmax, xscale, yscale = MOMENTS.unpack(packed)
    need(magic == MAGIC and n == 12 and xscale == yscale == 1000
         and 0 <= xmin < xmax <= 10000 and n*sxx > sx*sx, "moments schema")
    record = json.loads(model, object_pairs_hook=unique)
    need(type(record) is dict and record.keys() ==
         {"schema", "measurements_sha256", "moments_sha256", "df", "intercept_mv",
          "gain_mv_per_mkpa", "rss_mv2"}, "fit schema fields")
    need(record["schema"] == SCHEMA and record["measurements_sha256"] == TRAIN
         and record["moments_sha256"] == digest(packed) and type(record["df"]) is int
         and record["df"] == n-2 == 10 and encode(record) == model, "inconsistent frozen calibration")
    b0, b1, rss = (rational(record[key])
                   for key in ("intercept_mv", "gain_mv_per_mkpa", "rss_mv2"))
    # Verify frozen coefficients against sufficient-statistics normal equations.
    # The original measurements are not opened; no fit is performed again.
    need(n*b0 + sx*b1 == sy and sx*b0 + sxx*b1 == sxy
         and rss == syy - b0*sy - b1*sxy and rss > 0, "invalid frozen fit")
    xbar = Q(sx, n)
    centered = sxx - Q(sx*sx, n)
    s2 = rss / record["df"]
    points = check_section(read_named("blind", MAX_TEXT), BLIND, 3)
    report=[]
    for x, observed_mv in points:
        need(xmin <= x <= xmax, "unvalidated extrapolation")
        leverage = Q(1,n) + (x-xbar)**2 / centered
        pred_mv = b0 + b1*x
        width_mean = T_975_DF10*math.sqrt(float(s2*leverage))
        width_new = T_975_DF10*math.sqrt(float(s2*(1+leverage)))
        low, high = float(pred_mv)-width_new, float(pred_mv)+width_new
        enc = lambda v:round(float(v)/yscale,9)
        report.append({
            "pressure_kpa":x/xscale,"observed_v":enc(observed_mv),"fitted_v":enc(pred_mv),
            "mean95_v":[enc(float(pred_mv)-width_mean),enc(float(pred_mv)+width_mean)],
            "prediction95_v":[enc(low),enc(high)],"inside_prediction95":low<=observed_mv<=high,
        })
    result = encode({"schema": SCHEMA, "fit_sha256": digest(model),
                     "moments_sha256": digest(packed), "blind_sha256": BLIND, "rows": report})
    emit("validation",result)
    print(json.dumps({"validation_sha256": digest(result), "outside_prediction95":
                      sum(not row["inside_prediction95"] for row in report), "task": "predict"},
                      sort_keys=True, separators=(",", ":")))
