# Weighted three-channel sensor PCA

Find a dominant trend among three sensor channels, with user-supplied population weights. Legacy Linux acceptance covered a dense linear solve, and earlier LX graph/solver workflows address different questions; this adds an interpretable covariance mode rather than another solve.

The original `numpy.linalg.eigh` evaluates the symmetric covariance. Results include weighted mean and covariance, descending spectrum, explained fraction, and the unique dominant projector (not a sign-ambiguous eigenvector). Exact/near ties with a relative spectral gap of at most 256 binary64 eps do not report a unique mode. Constant data report neither a projector nor explained fraction. Eigensolver error and materially negative eigenvalues are separate outcomes. Inputs are data-only, 2–24 observations per case, exactly three channels, and at least two positive weights.

The [independent Fraction oracle](verify_workload.py) recomputes population moments exactly and proves the eigenpair relations using three orthogonal rational directions. It checks a large shared offset, tied top eigenvalues, rank-one covariance, and constant channels. Run `python3 -B host_check.py` from this directory with native NumPy/SciPy. [Host results](host-reference.json): four fixtures matched (max absolute error 5.33e-15); six malformed inputs refused; two numerical failure outcomes tested through injection. This is host evidence only.

The exact public compact v38 base ZIP has original `numpy/linalg/_linalg.pyc` SHA-256 `17ce6aad781917a2b5b23bb5ca0ef026ba4d562069dca053472716d6ec191bc5`. The staged source needs no new scientific overlay or native build; actual availability of the eigensolver's WASI path is still unverified. No guest, runtime changes, or Site deployment.

## Ordinary offline LX preparation

```sh
p=docs/lx-offline/weighted-sensor-pca
w=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$w/runtime" --profile integration
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$p/project_tool.py" prepare "$p/example.json" "$w/prepared" \
  --request-id public-v38-weighted-sensor-pca-once --runtime-build "$(node "$gate" --numpy-weighted-sensor-pca --runtime-build)"
node "$gate" --numpy-weighted-sensor-pca "$w/runtime/ode.wasm" "$w/runtime/integration-base.zip" "$w/runtime/loader.mjs" "$w/prepared"
```

The last command is [zero-instance admission](preflight.json), not execution. It selects the unchanged public v38 integration base, adds no native libraries and leaves the worker, WASM and existing profiles untouched. The ordinary data-only project is exactly 7,000 bytes and covers four deterministic fixtures. A [host-only certifier smoke](host-project-certifier-smoke.json) passed through the same strict envelope parser and independent Fraction oracle with host numerical data and a simulated receipt; its output was 1,796 bytes. A live WASI result is still required.
