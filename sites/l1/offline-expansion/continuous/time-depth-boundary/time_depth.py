"""Independent components of a time/depth plot across the 2024 New York fall-back."""
from datetime import datetime, timezone
from io import BytesIO
import json

ZONE = "America/New_York"
UTC = [datetime(2024, 11, 3, h, 30, tzinfo=timezone.utc) for h in (4,5,6,7)]
LOCAL = ["00:30-04:00", "01:30-04:00", "01:30-05:00", "02:30-05:00"]
Z = [[x + 2*y for x in range(4)] for y in range(3)]
VERTICES = [(0,11/8), (3/4,1), (1,7/8), (2,3/8), (11/4,0)]


def offsets(zone):
    return [t.astimezone(zone).isoformat(timespec="minutes") for t in UTC]


def dates():
    from dateutil.parser import isoparse
    parsed = [isoparse("2024-11-03T"+stamp) for stamp in LOCAL]
    return [int((t-parsed[0]).total_seconds()) for t in parsed]


def localize():
    import pytz
    return offsets(pytz.timezone(ZONE))


def transitions():
    from importlib.resources import files
    from zoneinfo import ZoneInfo
    with files("tzdata.zoneinfo.America").joinpath("New_York").open("rb") as fp:
        zone = ZoneInfo.from_file(fp, key=ZONE)
    return [offsets(zone), [t.astimezone(zone).fold for t in UTC]]


def interpolate():
    import contourpy
    grid = contourpy.contour_generator(z=Z, name="serial", line_type="Separate")
    return [line.tolist() for line in grid.lines(11/4)]


def layout():
    import kiwisolver as kv
    dx, dy, height = [kv.Variable(k) for k in ("dx","dy","height")]
    s = kv.Solver()
    for equation in (12 + 3*dx + 20 == 152, dy == 2*dx, height == 10 + 2*dy + 10):
        s.addConstraint(equation)
    s.updateVariables()
    return [v.value() for v in (dx,dy,height)]


def project():
    from fontTools.misc.transform import Transform
    tr = Transform(40, 0, 0, -80, 12, 170)
    pixels = [tr.transformPoint(p) for p in VERTICES]
    return [pixels, [tr.inverse().transformPoint(p) for p in pixels]]


def roundtrip():
    # Only deserialize our own in-memory fixed numeric fixture.
    import joblib
    import numpy as np
    b = BytesIO()
    joblib.dump(np.array(Z, dtype=np.int32), b, compress=0, protocol=4)
    b.seek(0)
    arr = joblib.load(b)
    return [str(arr.dtype), arr.tolist()]


def pools():
    # Import probe only; do not scan processes or change thread settings.
    from threadpoolctl import ThreadpoolController
    return ThreadpoolController.__name__


out = {}
for mod, work in (("dateutil", dates), ("pytz", localize), ("tzdata", transitions),
                  ("contourpy", interpolate), ("kiwisolver", layout),
                  ("fontTools", project), ("joblib", roundtrip), ("threadpoolctl", pools)):
    phase = "import"
    record = out[mod] = {}
    try:
        module = __import__(mod)
        record["version"] = getattr(module, "__version__", None)
        phase = "call"
        record["result"] = work()
    except Exception as exc:
        record.update(failed=phase, error=type(exc).__name__, message=str(exc)[:135])
print(json.dumps(out, sort_keys=True, separators=(",", ":"), allow_nan=False))
