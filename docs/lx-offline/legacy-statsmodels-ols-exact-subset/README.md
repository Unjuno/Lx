# Exact legacy Statsmodels OLS source subset

This is a second, narrower experiment after [the original API donor check](../legacy-statsmodels-ols/README.md). The original Statsmodels 0.14.5 wheel is pinned by the legacy engineering lock. The experiment takes only 44 of its original Python files (564,049 bytes) and keeps the license; no Linux native module is mounted. It calls the genuine `statsmodels.regression.linear_model.OLS` and `statsmodels.tools.tools.add_constant` in those files. It is intentionally **not** the old `import statsmodels.api` namespace or the complete wheel.

## One actual standalone WASI run

On the same pinned public wasi-python 0.1.7 donor/Wasmtime 51.0.0, the two fixed inputs passed 8/8 independent rational comparisons (max error 2.67e−15), exit 0, 4.332 s, and 13,615,502,052 Wasmtime fuel under the separate 24B/192 MiB diagnostic cap. The program refused cross-version Statsmodels imports: the 44 package sources came from the read-only 0.14.5 mount. Genuine NumPy 2.5.4/SciPy 1.18.1/pandas 3.1.0/Patsy 1.0.3 came from the donor. There was no Linux execution service, LX Worker, hosted job, or durable LX result.

## Local admission, not execution

The immutable local candidate is a 3,648-byte project plus 971,657-byte LX directory dependency. The directory contains the verified 0.14.5 Python subset and genuine Patsy 1.0.3, with licenses. The existing v71 parser accepted all 70 content hashes and refused both a wrong digest and a short byte stream in a local storage mock. No guest, upload, or hosted check was involved.

A live release would still need the authentic SciPy stats closure (including `chi2`, `skew`, `kurtosis`, `f`, and `t`) on the target. The v71 catalog does not bundle it. Standalone Wasmtime fuel is not the site's custom meter. Neither the old full API nor an LX/Sites run and recovery is certified here.

Read the saved numerical result with `python3 -IB verify_saved.py`. It needs only the standard library and starts no guests. For exact local packaging, `python3 -IB prepare.py LEGACY_STATSMODELS_WHEEL PINNED_PATSY_WHEEL` reports matching identities with no file writes. An optional `--write NEW_EMPTY_DIRECTORY` writes only the local immutable payloads. No command downloads dependencies or contacts L1.
