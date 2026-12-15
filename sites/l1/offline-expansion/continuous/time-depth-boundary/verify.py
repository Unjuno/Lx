"""Independent receipt audit for the fixed autumn time/depth fixture."""
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def same(actual, expected):
    if isinstance(expected, list):
        return (isinstance(actual, list) and len(actual) == len(expected)
                and all(same(a,b) for a,b in zip(actual,expected)))
    if isinstance(expected, (int, Q)):
        return type(actual) in (int,float) and Q(actual) == expected
    return actual == expected


def reference():
    # Eastern daylight time changes to standard time at 06:00 UTC here.
    times = [(hour, -4 if hour < 6 else -5) for hour in range(4,8)]
    local = [f"2024-11-03T{h+off:02d}:30{off:+03d}:00" for h,off in times]
    # Intersect 4*x+8*y=11 with each integer mesh line inside the rectangle.
    points = [[Q(i),Q(11-4*i,8)] for i in range(4) if 0 <= 11-4*i <= 16]
    points += [[Q(11-8*j,4),Q(j)] for j in range(3) if 0 <= 11-8*j <= 12]
    points.sort()
    pixels = [[40*x + 12, 170 - 80*y] for x,y in points]
    return {"dateutil": [0,3600,7200,10800], "pytz":local,
            "tzdata":[local,[0,0,1,0]], "contourpy":[points],
            "kiwisolver":[40,80,180], "fontTools":[pixels,points],
            "joblib":["int32",[[0,1,2,3],[2,3,4,5],[4,5,6,7]]],
            "threadpoolctl":"ThreadpoolController"}


def audit(out):
    expected = reference()
    need(out.keys() == expected.keys(), "component set")
    report = {}
    for name,target in expected.items():
        item = out[name]
        if "failed" in item:
            phase = item["failed"]
            fields = {"failed","error","message"}
            if phase == "call":
                fields.add("version")
            need(phase in ("import","call") and set(item) == fields, name)
            report[name] = "BLOCKED: " + phase + ": " + item["error"] + ": " + item["message"]
            continue
        need(set(item) == {"version","result"} and item["version"], name)
        need(same(item["result"], target), name + " value")
        category = {"threadpoolctl":"import only","tzdata":"resource only"}.get(name,"API")
        report[name] = "PASS: " + item["version"] + " " + category
    return report


if __name__ == "__main__":
    home = Path(__file__).resolve().parent
    r = json.loads((home/"terminal.json").read_bytes())
    for filename, key in (("time_depth.py","source"),("verify.py","verifier"),("run.mjs","runner")):
        need(sha256((home/filename).read_bytes()).hexdigest() == r[key+"_sha256"], key)
    need(r["hosted"] is False and r["guest_calls"] == 1 and r["stop_observed"] is True,
         "attempt")
    need(r["exit_code"] == 0 and r["termination"] is None and
         0 < r["fuel_used"] <= r["fuel_cap"] == 650000000, "terminal")
    raw = r["stdout"].encode()
    need(len(raw) == r["stdout_bytes"] < 4000 and sha256(raw).hexdigest() == r["stdout_sha256"],
         "output")
    print(json.dumps({"components":audit(json.loads(raw)), "stderr":r["stderr"]}, sort_keys=True))
