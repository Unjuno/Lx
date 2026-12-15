"""Small deterministic grid search for the old Optuna fixed case; not an Optuna module."""
from itertools import product
import json
from math import isfinite, prod
import numpy as np

MAX_TRIALS = 64


def finite_grid(search_space, objective, *, budget, seed):
    """Exhaust 1–4 integer axes within a maximum number of local, sequential evaluations."""
    if type(budget) is not int or not 1 <= budget <= MAX_TRIALS:
        raise ValueError("invalid trial budget")
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("expected a uint32 seed")
    if (type(search_space) is not dict or not 1 <= len(search_space) <= 4
            or any(type(k) is not str or not 1 <= len(k) <= 32 for k in search_space)):
        raise ValueError("expected 1 to 4 bounded, named axes")
    names = sorted(search_space)
    choices = [search_space[k] for k in names]
    if any(not isinstance(axis,(list,tuple)) or not 1<=len(axis)<=MAX_TRIALS
           or any(type(x) is not int or abs(x)>1_000_000 for x in axis)
           or len(set(axis))!=len(axis) for axis in choices):
        raise ValueError("expected bounded, nonduplicate integer choices")
    if prod(map(len,choices))>budget:
        raise ValueError("budget cannot exhaust the requested grid")

    grid = list(product(*choices))
    np.random.RandomState(seed).shuffle(grid)
    trials = []
    for row in grid:
        params = dict(zip(names,row))
        result = objective(**params)
        try:
            valid = type(result) in (int,float) and isfinite(result)
        except OverflowError:
            valid = False
        if not valid:
            raise ValueError("objective must be a finite real Python scalar")
        trials.append({"params":params,"value":result})
    best = min(trials, key=lambda row:row["value"])
    return trials,best


def run_case():
    trials,best = finite_grid({"x":[0,1,2,3]}, lambda x:(x-2)**2, budget=4, seed=4)
    if ([row["params"]["x"] for row in trials]!=[0,1,3,2]
            or [row["value"] for row in trials]!=[4,1,1,0]
            or best!={"params":{"x":2},"value":0}):
        raise ValueError("historical Optuna grid result mismatch")
    return {"strategy":"finite_grid","trial_count":len(trials),"seed":4,
            "trials":trials,"best":best}


if __name__ == "__main__":
    print(json.dumps(run_case(),sort_keys=True,separators=(",",":"),allow_nan=False))
