"""Independent bounded MILP oracle: no SciPy, reads captured guest JSON."""
import json
import math
import sys
from fractions import Fraction as F

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

p = json.load(sys.stdin)
require(p["scipy"] == "1.18.1" and p["providers"] == [
    "scipy.optimize._highspy._core", "scipy.optimize._highspy._highs_options"], "runtime identity")
require(set(p["cases"]) == {"integer", "continuous"}, "cases")
grid = [(3*x+2*y, x, y) for x in range(3) for y in range(3)
        if 2*x+y <= 4 and x+2*y <= 4]
require(len(grid) == 6 and max(grid) == (6, 2, 0), "enumerated reference")
# 4/3 times the first constraint plus 1/3 times the second.
require(F(4,3)*4 + F(1,3)*4 == F(20,3), "LP dual bound")
references = {"integer":(2,0,-6), "continuous":(F(4,3),F(4,3),-F(20,3))}
for name,(x,y,z) in references.items():
    rec = p["cases"][name]
    require(rec["success"] is True and type(rec["status"]) is int and rec["status"] == 0, name)
    a,b = rec["x"]
    v = rec["objective"]
    require(all(type(i) in (int,float) and math.isfinite(i) for i in (a,b,v)), "nonfinite")
    require(max(abs(a-x),abs(b-y),abs(v-z),abs(v+3*a+2*b),
                -a,-b,2*a+b-4,a+2*b-4) <= 1e-7, name + " accuracy/feasibility")
    if name == "integer":
        require(max(abs(a-round(a)),abs(b-round(b))) <= 1e-7, "integrality")
    notes = rec["notices"]
    require(all("Unrecognized options detected" in note and "threads" in note
                for note in notes), "unexpected solver warning")
require(p["cases"]["integer"]["objective"] > p["cases"]["continuous"]["objective"], "relaxation gap")
print(json.dumps({"verified_cases":2,"integer_min":-6,"relaxed_min":-20/3}))
