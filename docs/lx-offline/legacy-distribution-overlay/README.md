# Legacy distribution evidence after the fixed 114-row audit

This additive audit uses GitHub main at `352b19b93ca2f726aa1b6d3182d4fd2be3a91cdb`. It does not rewrite the historical `6642c8e79d1040a3f85d75f7da77ebdff7ca397c` selection or the original Linux lock at `eb36f74e482edd41fbb5911754a28160037a12a3`. The four Linux lockfiles have 150 rows and 114 consistent normalized distribution names. The bootstrap-only pip lock is excluded. This is not the 38 original scientific cases or the three isolation controls.

| Strongest evidence admitted in this snapshot | Distributions |
| --- | ---: |
| Scoped exact-version real **local LX** WASI | 18 |
| Different version or substitute, **local LX** WASI | 8 |
| Exact version/API or underlying subset on **another** WebAssembly runtime | 4 |
| Standalone C/WASM kernel only, not the Python distribution | 1 |
| Native Linux only | 1 |
| No qualifying evidence admitted by this comparison | 82 |

The original `16 / 8 / 90` counts are unchanged at the original snapshot. The two additions in the same exact-version local tier are the already-published Dask 2025.5.1 synchronous sum and Optuna 4.3.0 in-memory grid. The latter uses the original GridSampler with a deferred, unused SQLite import. This audit performs no new Optuna work. Dask's larger directory was staged under its verified hash into mock storage; the evidence is not a successful transfer to Sites.

The other-runtime tier is control 0.10.2 and SALib 1.5.1 on a public CPython WASI donor, the original statsmodels 0.14.5 direct-module OLS subset on that kind of donor, and h5py 3.13.0 on standalone **Pyodide/Emscripten**, not LX WASI. Statsmodels 0.15.0 exercised the top-level API separately; the exact older top-level API is unverified on LX. PyWavelets db2 authentic C kernels do not establish Python `pywt`; PyAMG native execution does not establish a C++/NumPy target link. The newer SciPy-vendored HiGHS is not original `highspy`, and the fixed NetCDF4 file is not `netCDF4.Dataset`.

More evidence for already admitted libraries includes #178 (original SciPy/pandas result, different versions), original meshio / three-level scikit-fem / SymPy operations, and #186–189's normal Project flows. In-process storage and synthetic expiry are never promoted to a live stored result. A distribution used only as a dependency, generated C without linkage, an import, the source-only `v71` mock, and a rejected run are not scientific success.

[coverage.tsv](coverage.tsv) lists all 114 distributions. The `exact_original_api` column links reviewed **post-baseline** evidence of the original API; a blank does not invalidate older scoped evidence. [overlay.json](overlay.json) pins each added observation and limitation. In particular, no current v71 original execution plus same saved-result read is admitted **by this audit**. That is not a claim that no deployment or no earlier hosted job exists.

## Reproduce without network or a new guest

With the pinned objects already present in a Git clone:

```sh
python3 -IB docs/lx-offline/legacy-distribution-overlay/verify.py --repo .
python3 -IB docs/lx-offline/legacy-distribution-overlay/verify.py --repo . --format tsv
```

A partial clone with missing objects stops; it does not fetch them. For authorized read-only environments without the complete clone, `--corpus PATH` accepts the same raw public Git objects named by immutable blob IDs. Fetching/creating that corpus is outside the verifier. The verifier recomputes every blob ID, derives the legacy denominator, checks explicit terminal/observed-result fields, and does not contact LX. It checks the pinned evidence, not arbitrary package semantics. Its success is not deployment, ABI parity, access to the exact runtime, or approval.

## Concrete release gates

1. **#178** remains the smallest approved scientific candidate. Its old output is confirmed locally; verify the actual owner-only v71 package, worker/runtime and same retained-object binding before any effective approval to run. An archive opt-in, mock retention or two immediate reads is not by itself a proven durable hosted archive fetch.
2. For **Dask**, the pinned pure-Python calculation is already possible locally. The remaining gap is a proven ordinary path for the large pinned directory, immutable dependency ZIPs, and same-job storage. Do not relabel indexed transport or the known mock seed as that path.
3. For **control/SALib/statsmodels/PyWavelets/h5py/PyAMG**, preserve the distinct runtime and ABI gaps recorded in the overlay. Validate an actual target import and original numerical operation before claiming conversion. No universal compile, policy change, download, or release is implied.
