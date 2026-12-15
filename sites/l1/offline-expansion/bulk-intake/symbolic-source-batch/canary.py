"""Closed synthetic common-path operations, never import ambient packages."""
import json
import zipimport

import multipledispatch
import slicer
from multipledispatch import Dispatcher
from slicer import Alias, Slicer

for module in (slicer, multipledispatch):
    assert isinstance(module.__loader__, zipimport.zipimporter)
    assert module.__loader__.archive in INPUT_ARCHIVES

pair = Slicer(
    raw=[[8, 1], [3, -2], [5, 0]], score=[[16, 2], [6, -4], [10, 0]],
    sample=Alias(["m1", "m2", "m3"], 0), columns=Alias(["mag", "phase"], 1),
)
phase = pair[:, "phase"]
single = pair["m2", "phase"]
assert phase.raw == [1, -2, 0] and phase.score == [2, -4, 0]
assert single.raw == -2 and single.score == -4 and single.sample == "m2"

combine = Dispatcher("fixed_combine")
combine.add((int, int), lambda a, b: a+b)
combine.add((str, str), lambda a, b: a+":"+b)
assert combine(2, 5) == 7 and combine("x", "y") == "x:y"
try:
    combine(b"bytes", 1)
except NotImplementedError:
    rejected = True
else:
    rejected = False
assert rejected

print(json.dumps({"dispatch":[combine(2, 5), combine("x", "y"), rejected],
                  "raw":phase.raw, "score":phase.score, "selected":[single.raw, single.score]},
                 sort_keys=True,separators=(",", ":")))
