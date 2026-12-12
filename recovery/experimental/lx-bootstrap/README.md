# Upstream percentile bootstrap candidate (not published on L1)

This build exports `lx_bootstrap.percentile_mean`, not `scipy.stats`. The pinned [SciPy v1.18.1 source](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc/scipy/stats) supplies the bootstrap, quantile and companion modules. The packer checks six upstream Git blob IDs (five modules and the SciPy BSD license), includes their original license, and changes only qualified imports/calls to point to the bundled modules in the separate namespace. The wrapper adds CPU input bounds; it does not reimplement bootstrap.

Run against an independently fetched tree at the pinned revision and a host that actually has SciPy 1.18.1:

```sh
python build_lx_bootstrap.py /path/to/pinned/scipy-source lx_bootstrap.zip
python smoke_lx_bootstrap.py lx_bootstrap.zip
```

Two builds were byte identical on the local toolchain: **46,313 B**, SHA-256 `203e3c6ecd5a18924a2ecc820ba42f16b1d7a9fddfd3f1ecc5e81533fbd98d2b`. The local numeric test has **not** passed: the available host ran SciPy 1.17.0, which lacks the 1.18 `scipy._external` package name. A diagnostic-only alias for that name exposed the next missing symbol, `_count_nonmasked` in `scipy._lib._array_api`. Neither workaround is part of the archive. The owner-only L1 has the 1.18 `scipy._external.array_api_extra` name, but its subset has not yet been checked for the extra `_quantile` symbols, including `_count_nonmasked` and `special.betainc`. Do not claim loaded, tested or deployed on L1. Test the remaining imports first, then compare the percentile CI to the pinned upstream reference on a compatible runtime.
