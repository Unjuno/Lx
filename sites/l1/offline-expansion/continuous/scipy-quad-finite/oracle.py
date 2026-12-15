import math
import json
import sys
from fractions import Fraction

p = json.load(sys.stdin)
expect = {
    "gaussian": math.sqrt(math.pi)/2 * (math.erf(2)+math.erf(1)),
    "breakpoint": float((Fraction(4,3)**2 + Fraction(5,3)**2)/2),
    "endpoint": 2.0,
}
assert set(p) == {"scipy",*expect}
assert p["scipy"] == ("1.17.0" if sys.argv[1:] == ["--host"] else "1.18.1")
err = {}
for k,v in expect.items():
    row = p[k]
    err[k] = abs(row["value"] - v)
    assert math.isfinite(err[k]) and err[k] <= 1e-11, (k, err[k])
    assert math.isfinite(row["estimate"]) and 0 <= row["estimate"] < 1e-10
    assert type(row["neval"]) is int and 1 <= row["neval"] <= 1000
assert "points" not in p["gaussian"] and "points" not in p["endpoint"]
assert p["breakpoint"]["points"] == [-1, 1/3, 2]
print(json.dumps(dict(independent_checks=len(err),max_abs_error=max(err.values()),errors=err),sort_keys=True))
