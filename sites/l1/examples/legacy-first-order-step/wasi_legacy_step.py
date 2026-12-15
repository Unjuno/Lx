"""One finite, dependency-free reference of the old 1/(s+1) step fixture."""
import json
from math import expm1

INTERVALS = 100
END_S = 5.0


def specimen():
    # The old NumPy linspace constructs binary64 points from i*step and
    # assigns the requested endpoint exactly.
    dt = END_S / INTERVALS
    times = [i*dt for i in range(INTERVALS)] + [END_S]
    weight = -expm1(-dt)
    # For y' + y = 1, hold the unit input across each interval. Integrate
    # by the exact scalar transition and start with zero stored state.
    # The independent validation evaluates 1-exp(-t) at each whole time.
    y = [0.0]
    for _ in range(INTERVALS):
        previous = y[-1]
        y.append(previous + weight*(1.0-previous))
    return {"schema":"lx.legacy-step/1","times_s":times,"outputs":y}


if __name__=="__main__":
    print(json.dumps(specimen(),sort_keys=True,separators=(",",":"),allow_nan=False))
