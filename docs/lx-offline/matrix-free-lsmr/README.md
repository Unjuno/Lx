# Reconcile sensor and gradient measurements with original SciPy LSMR

Estimate a profile from partial point readings and noisy adjacent differences. A zero point weight marks a missing reading, not a measured zero. The forward operator computes weighted point values and weighted differences; its adjoint scatters those residuals back onto each sensor. It never forms the dense system matrix. An optional nonnegative damping coefficient adds a squared-norm penalty and fixes the otherwise arbitrary baseline in gradient-only input. It is not an uncertainty estimate or evidence of a physically known baseline.

The [source builder](build_lsmr.py) verifies and copies SciPy's exact original `lsmr.py` and extracts its unchanged Givens helper from `lsqr.py`, both at [e4e854ea](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc). A narrow LX operator protocol supplies shape, matvec and rmatvec; no generic sparse matrix or LinearOperator compatibility is claimed. The data workflow accepts 2–16 points, strictly positive edge weights, nonnegative point weights and damping, and 1–64 iterations. It reports unanchored, iteration-cap and condition-limit statuses without treating those states as a solved estimate.

The [exact rational oracle](oracle_lsmr.py) independently materializes the tiny reference matrix, solves its normal equations, and checks both residual norms. It also establishes that the one-iteration fixture cannot satisfy the full normal equations even at the exact optimum along its first Krylov direction. The [host receipt](host-reference.json) covers partial observations, damped full and gradient-only problems, unanchored refusal, iteration cap and exact zero. Maximum solution error among the four solved fixtures was 4.84e-15; the independently evaluated one-step normal residual was 5.505.

To reproduce, fetch `lsmr.py` and `lsqr.py` from the pinned commit's `scipy/sparse/linalg/_isolve` into `src`, copy this folder to a temporary directory, and run `python3 -IB build_lsmr.py src mhost/scipy` then `python3 -B host_lsmr.py`. Host evidence uses the exact target algorithm with host NumPy, not a target guest. No native build or Sites changes.

## Ordinary offline LX job

```sh
p=docs/lx-offline/matrix-free-lsmr
work=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$work/runtime" --profile integration
mkdir "$work/src"
rev=e4e854eaa8f18d807cd3496028e257e36caa93cc
for f in lsmr.py lsqr.py; do
  curl -fLsS "https://raw.githubusercontent.com/scipy/scipy/$rev/scipy/sparse/linalg/_isolve/$f" -o "$work/src/$f"
done
python3 -IB "$p/build_lsmr.py" "$work/src" "$work/runtime/integration-base.zip" "$work/lsmr.zip"
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$p/project_tool.py" prepare "$p/example.json" "$work/prepared" \
  --request-id public-v38-lsmr-once --runtime-build "$(node "$gate" --scipy-matrix-free-lsmr --runtime-build)"
node "$gate" --scipy-matrix-free-lsmr "$work/runtime/ode.wasm" "$work/lsmr.zip" "$work/runtime/loader.mjs" "$work/prepared"
```

Omitting a durable START token performs [zero-instance admission](preflight.json). The scoped ZIP recipe preserves the original LSMR solver member byte-for-byte and replaces only five pinned import/adapter records; there are no duplicate paths and there is no change to the existing base runtime or other profiles. The bounded job caps the aggregate number of sensors and returns parameters, equation and normal residuals, and forward/adjoint probes. The exact rational verifier independently checks the probe vectors and certifies the unanchored and one-iteration outcomes.

## Measured offline acceptance

One public WASI guest ran original SciPy 1.18.1 LSMR through repository MCP. The [terminal](terminal.json) confirms 1.648 s and 179,436,883 of 650,000,000 fuel, normal observed stop and two identical saved-job reads. All four numerical solutions matched the exact rational reference within 5.106e-15; independent forward and adjoint probes matched exactly, and maximum independently recomputed normal residual was 6.101e-14. The unanchored calculation was not represented as solved, and the one-iteration case returned status 7 as expected. No replay or hosted change.
