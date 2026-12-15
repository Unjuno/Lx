# SciPy PPoly on offline LX

One genuine SciPy 1.18.1 `PPoly` piecewise quadratic passed 25 analytic checks: eight values each of the function and its first two derivatives, plus the integral. Pointwise max absolute error was zero and the integral was the float64 representation of 23/3. An observed clean run used 378,099,978 of 520,000,000 fuel and took 3.069 s; see the [terminal record](guest-journal-1/terminal.json).

This distinct candidate adds only `scipy.interpolate._ppoly` beyond the verified [SciPy spline profile](../scipy-spline-bounded/); 42 WASI imports and the 96 MiB cap remain unchanged. The otherwise unused multivariate routine is deferred rather than emulated. No QuTiP startup, Qobj, broader SciPy compatibility, or Sites use was tested. The archive and binaries are not distributed.
