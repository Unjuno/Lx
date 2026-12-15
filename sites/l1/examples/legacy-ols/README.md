# Fixed legacy OLS calculations in LX

This fixture reproduces the [legacy Statsmodels calculation](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py) for `x=0,…,5` and `y=1+2*x`. It uses centered sums and a residual sum of squares; the recovered coefficients are **[1, 2]**, R² is **1**, and the residual sum of squares is **0**. **Statsmodels did not run.** This is a bounded one-predictor calculation with an intercept, not the Statsmodels OLS API.

A different, non-perfect fit uses `x=[-2,0,1,4]` and `y=[-3,2,3,8]`. Independent exact rational normal equations yield intercept `29/25`, slope `134/75`, R² `4489/4575` (≈.98120218579235), and residual sum of squares `86/75`. The maximum observed absolute difference was **2.22e-16**, within the predeclared **1e-12** tolerance. The exact oracle also checks that the residuals have zero sum and are orthogonal to the predictor.

## Evidence and reproduction

- Host tests: **5/5**. Wrong shapes, constant predictor or response, nonfinite numbers, booleans and samples outside the bounded domain are rejected.
- [Archived local LX WASI](archived-wasi.json): one real Python 3.15.2 guest, normal exit, empty stderr, no termination error; **37,270,144 fuel**, 1.589 seconds in this local observation. Stdout **214 bytes**, SHA-256 `38970831c182c4f7abc56b08bc7afa5848ff24dd8bb85ddc182fd2909b6f0224`. A separately implemented JavaScript BigInt oracle verified both outputs, without using host output as a golden.
- No package installation, current Site, or hosted or CI verification. No general fitting, inference, confidence intervals, multiple regressors, or arbitrary-data conditioning claim.

```sh
python3 -B -m unittest -v test_wasi_legacy_ols
node verify_archived_wasi.mjs "$ARCHIVED_CHECKOUT"
```

Use an already-present reviewed legacy checkout with the pinned `dist/server/wasi` loader, WASM and shim, and `fixtures/site-wasi/research-integrated.zip.gz`. A differing archive or script is rejected before loading the guest.
