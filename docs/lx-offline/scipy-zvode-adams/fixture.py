"""Direct SciPy 1.18.1 complex ZVODE/Adams probe, not a QuTiP import."""
import json
import math
import scipy
from scipy.integrate import ode

def rhs(t, psi):
    a, b = psi
    return [-0.5j * b, -0.5j * a]

driver = ode(rhs).set_integrator("zvode", method="adams",
                                  rtol=1e-10, atol=1e-12, nsteps=500)
driver.set_initial_value([1.0 + 0.0j, 0.0j], 0.0)
rows = []
for t in (0.0, math.pi/3, math.pi/2, 2*math.pi/3, math.pi):
    state = driver.y if t == 0.0 else driver.integrate(t)
    a, b = map(complex, state)
    rows.append({"t":float(driver.t), "ok":bool(driver.successful()),
                 "a":[a.real,a.imag], "b":[b.real,b.imag]})
print(json.dumps({"scipy":scipy.__version__,"solver":type(driver._integrator).__name__,
                  "method":driver._integrator.meth,"rows":rows},
                 sort_keys=True, allow_nan=False))
