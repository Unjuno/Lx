# Mixed outcome of genuine SciPy stats and MILP smoke

One isolated qualified WASI guest used metered `d175dfc5…` and dependency ZIP `b4cb0875…` (the 146-registration candidate). Genuine SciPy 1.18.1 `optimize.milp` passed: unique integer optimum `(1,2)` with objective `-10`, constraint value 7, status 0 and MIP gap 0. An independent enumeration of eight feasible integer points confirms the optimum; the continuous relaxation value `-10.5` is not an integer optimum.

The real `scipy.stats` import failed, and produced no confidence interval. `_continuous_distns.py:13` requires `BSpline` from the missing `scipy.interpolate` package. The combined guest intentionally returned exit 1 because one case was blocked. [Terminal receipt](smoke.terminal.json): 767 bytes of stdout, empty stderr, no trap, 524,857,153/650M fuel, 96 MiB declared cap. No repeat or live route. Prior FFT/LP results are not unmodified empirical regression tests of this new profile.
