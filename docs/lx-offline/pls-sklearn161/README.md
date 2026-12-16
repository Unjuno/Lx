# One-factor two-output partial least-squares calibration (offline LX)

Uses the unmodified original scikit-learn 1.6.1 cross-decomposition implementation (exact source pinned by Git blob), exposed as `PLSRegression(n_components=1, scale=False)` with genuine NumPy and SciPy linear algebra. No replacement kernel. This synthetic calibration fits eight training rows and predicts five held-out rows; a nuisance-only change from 7 to 99 must not change either prediction. Width mismatch and NaN must be rejected.

The independent Fraction oracle computes the rank-one cross-covariance direction from exact centered data, fits the projection analytically, and compares coefficients, intercepts, sign-invariant projection matrices and squared transformed coordinates, and both predictions at all five holdouts. It does not execute NIPALS, SciPy, or sklearn. Host control: 41 numeric comparisons (max abs 1.42e−14), two refusals. Host dependency versions are labeled in `host.json`.

Project, archive loader, exact existing WASM (42 imports, memory pages [640,1536]), and fixed 650M fuel contract passed zero-instance static admission, see `admission.json`. No native build, scientific guest or Sites change has occurred. Other component counts, scaling, sparse inputs, CCA/PLSSVD/PLSCanonical, and user-data endpoints are outside this fixture.
