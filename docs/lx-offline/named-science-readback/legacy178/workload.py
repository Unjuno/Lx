"""One fixed legacy Linux scientific smoke, using the original public APIs."""
from decimal import Decimal
import json
import sys

MAX_BYTES = 256
CASE_ID = "numpy-scipy-pandas"
FIXTURE = {
    "schema": 1,
    "cases": [{
        "id": CASE_ID,
        "matrix": [[3, 1], [1, 2]],
        "rhs": [9, 8],
        "keys": ["a", "a", "b"],
        "values": [1, 2, 4],
    }],
}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def rejected_constant(_):
    raise ValueError("nonfinite JSON value")


def object_from_pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def same(value, expected):
    if type(value) is not type(expected):
        return False
    if isinstance(expected, dict):
        return value.keys() == expected.keys() and all(
            same(value[k], expected[k]) for k in expected
        )
    if isinstance(expected, list):
        return len(value) == len(expected) and all(
            same(v, e) for v, e in zip(value, expected)
        )
    return value == expected


def read_workload(raw):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES, "input size")
    data = json.loads(
        raw.decode("utf-8"), parse_float=Decimal,
        parse_constant=rejected_constant, object_pairs_hook=object_from_pairs,
    )
    require(same(data, FIXTURE), "expected the unchanged legacy scientific case")
    return data["cases"]


def solve(cases):
    require(same(cases, FIXTURE["cases"]), "expected one fixed case")
    import numpy as np
    import pandas as pd
    import scipy
    from scipy.linalg import solve as dense_solve

    if sys.platform == "wasi":
        require(
            (np.__version__, scipy.__version__, pd.__version__)
            == ("2.5.4", "1.18.1", "3.1.0"),
            "unexpected WASI scientific versions",
        )
    case = cases[0]
    solution = dense_solve(
        np.asarray(case["matrix"], dtype=np.float64),
        np.asarray(case["rhs"], dtype=np.float64),
    )
    require(solution.shape == (2,) and bool(np.isfinite(solution).all()), "bad solution")
    table = pd.DataFrame({"k": case["keys"], "v": case["values"]})
    groups = table.groupby("k").v.sum().to_dict()
    require(
        all(type(value) is int or isinstance(value, np.integer) for value in groups.values()),
        "group sums must be integers",
    )
    return {
        "schema": 1,
        "outcome": "passed",
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "pandas": pd.__version__,
        "kernels": {
            "solve": "scipy.linalg.solve",
            "groupby": "pandas.DataFrame.groupby.sum",
        },
        "cases": [{
            "id": CASE_ID,
            "solution": solution.tolist(),
            "groups": {key: int(value) for key, value in groups.items()},
        }],
    }


if __name__ == "__main__":
    import hashlib
    import os

    fixture = b'{"schema":1,"cases":[{"id":"numpy-scipy-pandas","matrix":[[3,1],[1,2]],"rhs":[9,8],"keys":["a","a","b"],"values":[1,2,4]}]}\n'
    result = solve(read_workload(fixture))
    result["input_sha256"] = hashlib.sha256(fixture).hexdigest()
    raw = (json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
    fds = json.loads(os.environ["L1_OUTPUT_FDS"])
    require(type(fds) is dict and fds.keys() == {"legacy-178-result"}, "unexpected named output")
    fd = fds["legacy-178-result"]
    require(type(fd) is int and fd >= 3, "bad named output FD")
    require(0 < len(raw) <= 1024, "named result size")
    require(os.write(fd, raw) == len(raw), "short named result write")
