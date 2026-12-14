"""Deterministic synthetic example; no user data or external service."""
import json
import numpy as np
from scipy import stats

values = np.array([2.0, 4.0, 6.0, 8.0])
summary = {
    "count": int(values.size),
    "mean": float(values.mean()),
    "standard_deviation": float(values.std(ddof=1)),
    "normal_cdf_at_zero": float(stats.norm.cdf(0)),
}
assert summary["mean"] == 5.0
assert summary["normal_cdf_at_zero"] == 0.5
lx_emit("summary", json.dumps(summary, sort_keys=True).encode("utf-8"))
print("summary ready")
