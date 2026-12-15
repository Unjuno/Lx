# Archived v56 LX: SciPy 1.18.1 finite QUADPACK

One local Node/WASI guest called the original public SciPy `integrate.quad` API. No production Site was modified. This evidence does not cover `scipy.stats`, PyMC, `tanhsinh`, `nsum`, or other solvers.

| Integral | Independent reference | Measured | Evaluations |
| --- | --- | --- | --- |
| exp(−x²), [−1, 2] | √π·(erf(2)+erf(1))/2 | 1.6289055235748489 | 63 |
| abs(x−1/3), [−1, 2] with split at 1/3 | 41/18 | 2.277777777777778 | 42 |
| 1/√x, [0, 1] | 2 | 1.9999999999999984 | 231 |

All three passed with maximum absolute error 1.5543122344752192e−15. The oracle also checks SciPy version, finite error estimates, evaluation bounds, and the exact requested subdivision. The archived guest stopped normally after 2.802 seconds inside the loader, using 435,445,242 of 650,000,000 fuel, with 96 MiB memory limit and no stderr.

The fixture, standard-library oracle, runner, preflight, host comparison and guest journals are exact text copies. The binary and ZIP are not included; see the pinned SHA-256 values in the journals. Verification of these stored outputs does not replay the guest.
