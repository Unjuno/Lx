# Weighted three-channel sensor PCA

Find a dominant trend among three sensor channels, with user-supplied population weights. Legacy Linux acceptance covered a dense linear solve, and earlier LX graph/solver workflows address different questions; this adds an interpretable covariance mode rather than another solve.

The original `numpy.linalg.eigh` evaluates the symmetric covariance. Results include weighted mean and covariance, descending spectrum, explained fraction, and the unique dominant projector (not a sign-ambiguous eigenvector). Exact/near ties with a relative spectral gap of at most 256 binary64 eps do not report a unique mode. Constant data report neither a projector nor explained fraction. Eigensolver error and materially negative eigenvalues are separate outcomes. Inputs are data-only, 2–24 observations per case, exactly three channels, and at least two positive weights.

The [independent Fraction oracle](verify_workload.py) recomputes population moments exactly and proves the eigenpair relations using three orthogonal rational directions. It checks a large shared offset, tied top eigenvalues, rank-one covariance, and constant channels. Run `python3 -B host_check.py` from this directory with native NumPy/SciPy. [Host results](host-reference.json): four fixtures matched (max absolute error 5.33e-15); six malformed inputs refused; two numerical failure outcomes tested through injection. This is host evidence only.

The exact public compact v38 base ZIP has original `numpy/linalg/_linalg.pyc` SHA-256 `17ce6aad781917a2b5b23bb5ca0ef026ba4d562069dca053472716d6ec191bc5`. The staged source needs no new scientific overlay or native build; the eigensolver's WASI path was verified by the pinned job below. No guest, runtime changes, or Site deployment.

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

The last command is [zero-instance admission](preflight.json), not execution. It selects the unchanged public v38 integration base, adds no native libraries and leaves the worker, WASM and existing profiles untouched. The ordinary data-only project is exactly 7,000 bytes and covers four deterministic fixtures. A [host-only certifier smoke](host-project-certifier-smoke.json) passed through the same strict envelope parser and independent Fraction oracle with host numerical data and a simulated receipt; its output was 1,796 bytes. The actual WASI result is recorded below.

## Verified offline result

One ordinary LX job with genuine NumPy 2.5.4 returned all four expected weighted covariance and eigenspectrum results. Independent exact comparisons gave maximum absolute error 5.0e-15. The tied mode returned no projector; constant data returned neither a projector nor explained fraction; rank-one input retained the unique mode. The guest exited 0 with empty stderr at 1.501 seconds and 178,082,359 fuel, and repeating the result request did not launch another guest. See [START](started.json) and [terminal](terminal.json). The unchanged public runtime was exercised offline, not on hosted Sites.

## Read a verified result without rerunning

Imagine three sensor channels recording the same physical system with unequal confidence. The first [data-only example](example.json) records six observations in opposite pairs around a large baseline, with pair weights 3, 2, and 1. After centering each channel, the leading mode in the direction `(1,2,2)` accounts for **50% of weighted variance**. The returned projector represents the mode without choosing an arbitrary sign. The other cases show when **not** to display a direction: tied modes have no unique projector; constant data have no explained fraction.

From a clean checkout, run:

```sh
python3 -IB docs/lx-offline/weighted-sensor-pca/read_saved_example.py
```

This uses only the host standard library. It regenerates the exact 7,000-byte project in memory from pinned JSON, checks the immutable START and terminal, re-applies the independent oracle, and prints the saved covariance, projector, explained fraction and job ID. Limit pins are 96 MiB maximum linear memory, 650M fuel and 4,000/2,000 stdout/stderr bytes. It never invokes Node, a guest, or a network service. The verified output uses job `4d79fbac8e2a4592a54ee98d73918de0`. A one-byte receipt edit is refused.

To prepare your own sample, edit a **copy** of the JSON and use `project_tool.py prepare` with a new request ID. That validates the data and writes a bundle, but the historical admission gate and exact oracle bind this published fixture only; they do not certify a changed input or imply hosted availability.
