# scikit-learn 1.6.1: genuine BaseEstimator startup

No package startup result yet. Do not replay the already verified isolated
_check_build and _isfinite probes or the serial dependency guest.

## Established and next gates

1. Reuse original 1.6.1 _check_build object f48bed8d78777984e9efe83d6c847c47f73bd12f518180a477343bc5f5341ad7 and _isfinite object f08a4b9d38220631d4155b1c49dcb25cea9e7eb44a837650b2c92b09e6ff309a. A future consolidated binary must register both exact dotted modules; their isolated receipts do not yet prove the combined binary.
2. Import the real Python 1.6.1 closure, starting at sklearn/__init__.py and sklearn/base.py (Git blobs 34aaea702787cce1989eeca58272ebc901549b13 and 3343caa05ca02cc5de1b807a466ddbca54da0343). Preserve real sklearn package initialization; no stub packages or estimators.
3. Mount verified joblib 1.5.3 and threadpoolctl 3.6.0 project ZIP 40086b84f61d9376eb06cc953872483f3af632257d8e4e0831310b8e981e30b0. Set JOBLIB_MULTIPROCESSING=0 before import. Never exercise pool introspection. Their 259,749,230-tick serial probe is one independent data point, not a prediction of complete sklearn startup.
4. Static earlier blocker: official sklearn/utils/fixes.py eagerly imports scipy.stats, absent in Pair A. Its only stats uses are scipy.stats.mode in _mode. Separately audit/move that import into _mode for the startup-only slice; keep genuine SciPy mode behavior and let it fail explicitly if called without stats. No stats shim. Inspect remaining SciPy symbols before any guest.
5. Next native helper in the source chain: sklearn.utils._indexing -> extmath -> sparsefuncs_fast.csr_row_norms. Pin sparsefuncs_fast.pyx (Git blob 23261c59de3204ad4155a8e87ca2d316da598c57) and _typedefs.pxd (f77227466158055ba2a2d4c8db51f235400c7801), exact bytes included. Use Cython 3.3.0 release directives as with _isfinite and include this source root for relative cimports. _typedefs is a compile-time alias-only .pxd for this module; its own pinned .pyx (2d8eaab49e1b7d1b209760a8744cb52c051c35fc) is not automatically an import requirement. Require WASM object and PyInit_sparsefuncs_fast, inspect native/runtime symbols before any static link. Later isolated CSR norm test: rows [3,4], [0,0], [0,2] give squared norms [25,0,4], also input int32/int64 indices. This is a proposed test; not run.
6. Also audit startup route for murmurhash and _openmp_helpers (known imports, later). Do not grant parallel pools or claim OpenMP. First full genuine guest should only import BaseEstimator and clone, instantiate a one-parameter subclass, and verify get_params/set_params/clone without fitting, under a fixed fuel cap. Record first missing-module/symbol terminal instead of retrying.

The source-only objects and receipts are offline. No Sites or compatibility claim.
