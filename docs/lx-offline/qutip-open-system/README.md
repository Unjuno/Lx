# Dissipative qubit dynamics with QuTiP mesolve on offline LX

The original QuTiP 5.2.0 public `mesolve` and `liouvillian` ran with native SciPy ZVODE Adams. This extends the [legacy closed-system pass](../qutip-public-sesolve/) and [driven QuTiP workflow](../qutip-time-dependent/). The open-system ZIP adds only the unmodified upstream mesolve module plus its public export; the WASM and existing numerical modules are unchanged.

| Workload (8 times each) | Largest observable error | Largest density-element error | Largest trace error | Lowest raw eigenvalue after t=0 |
| --- | ---: | ---: | ---: | ---: |
| Amplitude damping + pure dephasing | 5.40×10⁻⁹ | 3.08×10⁻⁹ | 4.45×10⁻¹⁶ | 0.03425 |
| Thermal excitation + relaxation | 1.97×10⁻⁹ | 9.82×10⁻¹⁰ | 3.34×10⁻¹⁶ | 0.14150 |

Hermiticity error was zero, and none of the 16 unmodified density matrices had a negative eigenvalue. The separate sesolve regression passed with error 6.20×10⁻¹⁰. A single offline guest completed in **4.768 s**, exit 0, using **488,440,638/650,000,000 fuel** at the unchanged **96 MiB memory ceiling** (not measured peak). The only warning concerned optional Matplotlib.

Amplitude damping lowers the excited population exponentially, while damping and pure dephasing jointly damp the coherence. The thermal case approaches `up/(up+down)`. Independent host integration of the lab-frame Lindblad matrix equation with RK4 agreed with both closed-form density references within 5.49×10⁻¹⁴. The test checks X/Y/Z, populations, trace, Hermiticity, raw eigenvalues, and complete complex density elements. Output renormalization is off, and eigenvalues are not clipped.

## Use mesolve

```python
from math import sqrt
from qutip import basis, mesolve, sigmaz

g, e = basis(2, 0), basis(2, 1)
decay = g @ e.dag()
z = sigmaz()
result = mesolve(
    -0.465*z, e.proj(), [0.0, 0.5, 1.0, 2.0],
    c_ops=[sqrt(0.60)*decay, sqrt(0.17/2)*z],
    e_ops={"excited": e.proj(), "z": z},
    options={"store_states": True, "normalize_output": False},
)
print(result.e_data["excited"])
```

Read the [actual fixture](fixture.py), [independent host oracle](host-oracle.json), [start](receipt-attempt.json), and [terminal](receipt-terminal.json). `python3 -B verify.py` checks only the recorded text; it starts no computation. To rebuild just this archive from the exact legacy WASM/ZIP and prior receipts, `overlay.py` takes the legacy runtime directory, upstream QuTiP 5.2.0 `qutip/solver/mesolve.py`, the driven guest terminal JSON, and a new output directory. It checks the upstream Git blob and rejects unrelated archive changes.

Scope: two one-qubit Lindblad workflows on the offline LX WASI profile and the verified closed-system regression. No guarantee of positivity for arbitrary integrator settings or systems, no binaries distributed, and no Sites deployment or other-user access claim.
