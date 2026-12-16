# Time-dependent QuTiP on offline LX

The [same QuTiP 5.2.0 runtime used for the legacy Qobj/sesolve pass](../qutip-public-sesolve/) passed two more workloads using original public `QobjEvo` and `sesolve`. Each uses four named observables through `Result.e_data`: X, Y, Z, and the excited-state population. The solver stores the complex ket at each time without renormalizing output.

| Workload | Actual test | Largest observable error | Largest state-amplitude error |
| --- | --- | ---: | ---: |
| Rotating magnetic field | Callable X/Y drive, 10 irregular output times, genuinely noncommuting Hamiltonians | 4.63×10⁻⁸ | 2.57×10⁻⁸ |
| Sampled cubic pulse | 7 irregular input knots, 8 output times, native QuTiP interpolation | 1.95×10⁻⁷ | 9.27×10⁻⁸ |

The rotating-field commutator Frobenius norm was 0.5378816284 at the tested times, so integrating a scalar pulse area would not solve that case. The independent reference transforms to a constant Hamiltonian in the rotating frame and reconstructs the lab-frame spinor. The sampled X pulse instead admits an exact pulse-area reference. Independent host RK4 integration in the lab frame agreed with the analytic state amplitudes within 1.15×10⁻¹³ for both. In the guest the sampled interpolation error was 4.44×10⁻¹⁶ at six interior probes.

One admitted guest ran both cases with genuine SciPy ZVODE Adams. **4.063 s, exit 0, 487,422,059 of 650,000,000 fuel, unchanged 96 MiB memory ceiling** (not peak memory). The original QuTiP source identities, native ZVODE and native SciPy spline provider were checked. Only the optional Matplotlib warning appeared. The legacy archive and recorded pass were preserved.

## Use the callable API

```python
from math import cos, sin
from qutip import QobjEvo, basis, sesolve, sigmax, sigmay, sigmaz

def drive_x(t, w):
    return cos(w*t)

def drive_y(t, w):
    return sin(w*t)

x, y, z = sigmax(), sigmay(), sigmaz()
h = QobjEvo([0.605*z, [0.415*x, drive_x], [0.415*y, drive_y]],
            args={"w": 0.71}, function_style="pythonic")
r = sesolve(h, basis(2,0), [0.0, 0.13, 0.49, 0.91],
            e_ops={"x": x, "y": y, "z": z, "excited": basis(2,1).proj()})
print(r.e_data["z"])
```

For sampled input the tested path is `coefficient(samples, tlist=knots, order=3)`, then `QobjEvo([[operator, sampled_coefficient]])`. The [fixture](fixture.py) contains both full runs and their references. The [saved independent oracle](host-oracle.json) and guest evidence can be verified without repeating either computation:

```sh
python3 -B verify.py
```

To independently recompute only the mathematical reference on a host, use `python3 -B fixture.py --oracle-only`.

This is offline LX evidence for small, closed systems, not full QuTiP solver coverage, native string-coefficient compilation, plotting, or a Sites deployment.
