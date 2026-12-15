"""Oracle-bounded calibration using the official cmaes.CMA optimization loop."""
import json
from math import fsum, isfinite
import sys

import cmaes
import numpy as np

# Four synthetic response measurements and three coupled parameters. The
# optimizer sees only objective observations, never the gradient or optimum.
A = ((4, 3, -1), (2, -3, 2), (3, -1, 4), (1, 2, 3))
Y = (-1.4453125, 6.265625, 6.6953125, 3.1640625)
BOUNDS = ((-2., 2.), (-2., 1.), (0., 2.))
START = (-1., 0., .25)
OPTIMUM = (.5, -.75, 1.25)
BEST_POSSIBLE = 12255/16384
POPULATION, MAX_GENERATIONS, SEED = 8, 48, 23
TOLERANCE = 1e-5
WASI_ZIP_PREFIX = "/work/dependency-"


def objective(x):
    if (len(x) != 3
            or any(isinstance(a, (bool, np.bool_)) or not isinstance(a, (int, float, np.integer, np.floating))
                   or not isfinite(a) or not lo <= a <= hi for a, (lo, hi) in zip(x, BOUNDS))):
        raise ValueError("candidate is non-numeric, non-finite or outside the declared bounds")
    values = tuple(map(float, x))
    return fsum((fsum(a*b for a, b in zip(row, values))-y)**2 for row, y in zip(A, Y))


def calibrate(max_generations=MAX_GENERATIONS):
    if (type(max_generations) is not int
            or not 1 <= max_generations <= MAX_GENERATIONS):
        raise ValueError("generation cap is outside the fixture contract")
    if cmaes.__version__ != "0.13.1" or (
            sys.platform == "wasi" and not cmaes.__file__.startswith(WASI_ZIP_PREFIX)):
        raise RuntimeError("cmaes is not the required pinned optional Python source ZIP")
    optimizer = cmaes.CMA(mean=np.array(START), sigma=.45, bounds=np.array(BOUNDS),
                         n_max_resampling=12, seed=SEED, population_size=POPULATION)
    if optimizer.population_size != POPULATION:
        raise RuntimeError("unexpected optimizer population")
    best, initial = START, objective(START)
    score, calls = initial, 1
    for generation in range(1, max_generations+1):
        observations = []
        for _ in range(POPULATION):
            x = optimizer.ask()
            loss = objective(x)  # validates each proposal before using it
            calls += 1
            if loss < score:
                best, score = tuple(map(float, x)), loss
            observations.append((x, loss))
        optimizer.tell(observations)
        if score - BEST_POSSIBLE <= TOLERANCE/10:
            break
    gap = score - BEST_POSSIBLE
    error = max(abs(a-b) for a, b in zip(best, OPTIMUM))
    if not -2e-12 <= gap <= TOLERANCE or error > .002:
        raise ArithmeticError("bounded CMA run did not meet the independent oracle")
    return {"cmaes": cmaes.__version__, "seed": SEED, "generations": generation,
            "evaluations": calls, "best_x": best, "best_loss": score,
            "initial_loss": initial, "gap": gap, "max_parameter_error": error}


if __name__ == "__main__":
    print(json.dumps(calibrate(), sort_keys=True, separators=(",", ":"), allow_nan=False))
