"""Read a saved module result and compare it to native PyWavelets 1.8.0."""
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
import pywt

if pywt.__version__ != "1.8.0":
    raise ValueError("expected the reference PyWavelets distribution")
data = Path(sys.argv[1]).read_bytes()
receipt = json.loads(Path(sys.argv[2]).read_bytes())
if hashlib.sha256(data).hexdigest() != receipt["input_sha256"]:
    raise ValueError("result input mismatch")
cases = json.loads(data)["cases"]
coeff_error, reverse_error, signal_error, count = 0.0, 0.0, 0.0, 0
for src, row in zip(cases, receipt["cases"], strict=True):
    assert row["id"] == src["id"]
    x = np.array(src["values"], dtype=np.float64)
    oracle = pywt.wavedec(x, "db2", mode="periodization")
    inverse = pywt.waverec(oracle, "db2", mode="periodization")
    for target, actual in zip(oracle, row["coefficients"], strict=True):
        for e, v in zip(target, actual, strict=True):
            assert type(v) in (int, float) and math.isfinite(v)
            coeff_error = max(coeff_error, abs(float(e)-v))
            count += 1
    for e, v, x0 in zip(inverse, row["reconstruction"], x, strict=True):
        assert type(v) in (int,float) and math.isfinite(v)
        reverse_error = max(reverse_error, abs(float(e)-v))
        signal_error = max(signal_error, abs(float(x0)-v))
assert max(coeff_error, reverse_error, signal_error) <= 1e-10
print(json.dumps({"coefficient_scalars":count,"coefficient_max_abs_error":coeff_error,
                  "reconstruction_max_abs_delta":reverse_error,"input_max_abs_delta":signal_error},sort_keys=True))
