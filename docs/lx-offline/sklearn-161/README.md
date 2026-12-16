# scikit-learn 1.6.1: offline LX WASI

**[Start here: GaussianNB and Lloyd KMeans](CLASSICAL.md).** Both passed
fixed fit-and-predict checks using the strict LX project entry point on a
new offline metered build. There is no full-wheel or hosted claim.

**Bring your own numbers:** [prepare a numeric JSON job](JOBS.md) with
your training rows and queries. Both example jobs passed independent
reference checks. [Cluster scoring](SCORES.md) also passed on two 96-row
datasets using k-means++ and original scikit-learn scoring functions.
The [preflight summary](extra-preflight.json) records the dry checks only;
the linked pages contain the separate execution receipts.

[Weighted linear regression](LINEAR.md) accepts dense multi-output or
single-target CSR jobs. Both weighted examples passed separate exact
rational checks on this same offline WASI build.

[Regression forests and Tree SHAP](FOREST.md) use a separate metered
profile. A [single WASI job](forest-api/terminal.json) trained 24 trees,
predicted 24 rows including eight held out, and computed all 48
historical attributions through the scoped SHAP 0.47.2 TreeExplainer
API. Its CPU kernel and the scikit-learn 1.6.1 tree kernels are native
to the WASI build, not a fallback to a Linux wheel.

[HDBSCAN 0.8.40](HDBSCAN.md) accepts dense numeric rows without a
cluster count. Two offline fits recovered three separated groups and
a center surrounded by a ring with four noise points. The graph
reference checked all 164 membership strengths. This is a separate
metered build with the generic dense path, not the full package.

## Earlier weighted GaussianNB preflight

The original raw-input [preflight evidence](preflight.json) refers to the
[earlier builder](https://github.com/Unjuno/Lx/tree/a8b021589fa70305db2459a79d0279769facae6c/docs/lx-offline/sklearn-161).
The current builder adds an optional `--lloyd` path. Do not confuse the raw
preflight archives below with the repackaged strict project ZIPs.

This goes beyond the [startup package](STARTUP.md). It packages upstream
scikit-learn 1.6.1 [GaussianNB](https://github.com/scikit-learn/scikit-learn/blob/1.6.1/sklearn/naive_bayes.py)
and a fixed, weighted classification workload. It does **not** provide every
estimator, a complete wheel, or a hosted deployment.

## Build the project ZIP

Run from this directory with a local scikit-learn 1.6.1 source tree and the
archived LX inputs. Set `RECIPES` to the [pinned LX recipe directory](https://github.com/Unjuno/Lx/tree/4dc75da89dade6f1db636a8d52b55b6fcc14a08a/sites/l1/offline-expansion/continuous)
at commit `4dc75da89dade6f1db636a8d52b55b6fcc14a08a`. Its six
`cvxpy-osqp` support files supply the existing link and metering utilities;
no optimization solver is built or used. The serial packager reads the
installed joblib 1.5.3 and threadpoolctl 3.6.0 files and verifies their RECORD
hashes. No Linux runtime is used for the guest workload.

`LX_BUILD` is the retained CPython 3.15.2/SciPy WASI build root with pinned
objects and SDK. `WABT_BIN` contains the matching WABT binaries. `PAIR_A_DIR`
contains the archived LX loader, shim and compressed standard library.
The script verifies the two startup records and three further Git blob IDs.

```sh
sha256sum -c SHA256SUMS
python3 -IB build_gaussian_nb.py "$SKLEARN_SOURCE" gaussian-nb.zip
python3 -IB "$RECIPES/sklearn-serial-deps/build_serial.py" serial.zip > serial-manifest.json
python3 -IB gaussian_oracle.py
python3 -IB build_helpers.py "$LX_BUILD" "$SKLEARN_SOURCE" "$WABT_BIN" link --support "$RECIPES/cvxpy-osqp"
node run_gaussian.mjs "$PAIR_A_DIR" link gaussian-nb.zip serial.zip receipt
```

The last two commands are dry runs. The Node command checks input hashes only. It does **not** instantiate or
run a guest, or certify a native link. The runner requires the separately
verified [serial dependencies](https://github.com/Unjuno/Lx/blob/4dc75da89dade6f1db636a8d52b55b6fcc14a08a/sites/l1/offline-expansion/continuous/sklearn-serial-deps/README.md) and the
archived LX runtime profile. Do not rerun a guest with an unresolved receipt.

The 38-entry project ZIP was built twice, 162,290 B with SHA-256
`d8695681057c9e2ee4752c458574fd53fef834eb56f2adf89f14450a357216e8`.
The additional files are `naive_bayes.py`, `utils/multiclass.py` and
`utils/_unique.py`. The `_BaseNB` and `GaussianNB` class bodies, including
the original fitting and scoring mathematics, are byte-identical to upstream.
Only imports used by **other** discrete classifiers are moved to their real
call sites. Those other classifiers still require preprocessing and are not
supported by this ZIP. No substitute classifier, prediction table or model
weights are packaged.

## Acceptance criterion

The WASI fixture clones an unfitted estimator, trains it on eight two-feature
observations, checks the weighted sufficient statistics, predicts eight
held-out inputs and checks both the row sums and positive-class probabilities
within absolute error 1e-12. Class labels are -2 and 7. The independent
standard-library oracle uses exact rational second moments and direct
Gaussian densities. Its expected labels are `[-2, 7, -2, 7, -2, 7, 7, -2]`.
The last label changes to 7 without weights. These are reference values,
**not guest observations**. Only a clean terminal receipt for the matching
metered module and project inputs counts as a guest pass.
