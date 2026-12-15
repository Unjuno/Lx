# Offline LX: SciPy special-function likelihoods

One archived local WASI run used genuine SciPy 1.18.1 public `scipy.special` primitives (`gammaln`, `log_ndtr`, `xlogy`) and NumPy. The fixture is ordinary user-side composition, not an implementation or substitute for `scipy.stats` or PyMC. Neither package import nor API was tested; no Site or production deployment changed.

- Log-link Poisson GLM: log likelihood −4.4397292053084385, score (−1.5, −1.5), Hessian [[−7.5, −9.5], [−9.5, −18.5]].
- Binary probit including −8 and −12 tail arguments: log likelihood −111.29001112106677. The independent oracle derives this via `erfc` and verifies the other seven values by closed form.
- All eight independent checks passed with maximum absolute error 4.263256414560601e−14. The guest additionally checked `xlogy(0, 0)` and a log-link underflow case at −1000.
- 314,062,252 / 400,000,000 fuel; 96 MiB cap; 3.082 seconds inside the loader; exit 0, no stderr or termination, observed stop. One guest, no replay.
- `started.json` and `terminal.json` are verbatim recorded evidence. `run_likelihood.mjs` validates exact runtime, archive, loader, shim, fixture, and oracle hashes before invocation. The binary and archive are not included.
