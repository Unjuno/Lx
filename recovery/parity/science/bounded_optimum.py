"""A one-dimensional bounded allocation, testing interior and edge solutions."""
import json
import math
from scipy.optimize import fminbound

answers = []
for target, exact in ((0.25, 0.25), (1.5, 1.0)):
    def loss(x):
        return 4.0 * (x - target) ** 2 + 5.0
    x, val, flag, steps = fminbound(loss, 0., 1., xtol=1e-8, maxfun=80, full_output=True, disp=0)
    if (flag != 0 or not 0 < steps <= 80 or not 0 <= x <= 1 or not math.isfinite(val)
            or abs(x - exact) > 1e-6 or abs(val - loss(exact)) > 1e-6):
        raise ValueError("unexpected constrained optimum")
    answers.append([round(float(x), 5), round(float(val), 5)])
print(json.dumps(answers, separators=(",", ":")))
