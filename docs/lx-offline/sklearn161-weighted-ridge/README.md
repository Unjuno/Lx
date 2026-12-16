# Offline LX: weighted two-output Ridge with exactly collinear features

Train the original scikit-learn 1.6.1 `Ridge(solver="svd")` on six weighted synthetic rows, then predict two responses for five held-out rows. Feature three is exactly the sum of features one and two, so the design has three features but rank two; positive target-specific L2 penalties regularize the non-identifiable direction. Swapping penalties (1, 7) and (7, 1) verifies separate coefficient shrinkage in both targets. The intercept is intentionally not penalized.

The independent standard-library oracle solves the exact rational normal equations and checks 56 scalar results, covering held-out predictions, coefficients, intercepts, per-target objectives and stationarity. Maximum difference: 1.32e-13. Exactly one offline WASI guest completed: 541,010,539/650M fuel, 3,838 ms, 1,375 stdout bytes, exit 0 and empty stderr. START and terminal are retained and the saved output was rechecked without a guest replay.

The bounded archive uses byte-exact upstream Ridge/SVD methods and the pinned native NumPy SVD backend, with only a wrapper import closure. This tests dense weighted positive-penalty SVD; separate solvers, sparse inputs, logistic regression and API-wide parity are not qualified. Logistic was deferred because the relevant originals need more typed loss and optimizer support than this existing runtime path. No binary or hosted Sites change is included.

To audit the saved stdout, pass it to `python3 -IB oracle.py`. The runner defaults to a dry archive check; `--admit` is zero-instance, and `--run` requires an exact admission and exclusive scientific guest slot.
