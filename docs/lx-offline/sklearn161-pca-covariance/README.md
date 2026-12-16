# Offline LX: covariance PCA, whitening and held-out reconstruction

This example runs upstream scikit-learn 1.6.1 PCA (`svd_solver="covariance_eigh"`) on six training rows of three numeric features. It keeps two components, then transforms and reconstructs five different held-out rows with and without whitening. The archive uses the pinned native WASI NumPy eigensolver. Only imports for the unused ARPACK, sparse centering, and MLE paths were moved; the PCA and base transformer math is unchanged.

An independent standard-library oracle derives an exact rational three-axis rotation, covariance spectrum, retained projections, and residuals. Retained variances are 32.4 and 14.4; the discarded variance is 3.6. Sample covariance after whitening is the identity. Squared held-out reconstruction errors are [9, 0, 36, 9, 0]; unlike an in-sample smoke, those checks include an entirely omitted-axis point and points within the retained subspace. All 110 numerical checks pass, largest error 1.43e-14.

Exactly one measured offline guest: 539,812,429 of 650M fuel, 3,536 ms inside the runner, 1,831 bytes stdout, exit 0, empty stderr. See `dispatch.json`, `guest/started.json`, and `guest/terminal.json`. This validates the dense synthetic fixture only, not other solvers, sparse PCA, arbitrary uploads, performance in hosted Sites, or a historical Linux fixture.

Run `python3 -IB oracle.py` against the saved guest stdout to independently check the result without running the guest. `run_pca.mjs` defaults to dry validation, and `--admit` checks the candidate without instantiating a guest. Rebuild from the exact source blobs in `upstream-pins.json` with `pack_pca.py` and the documented offline runtime. No binary or Sites update is included.
