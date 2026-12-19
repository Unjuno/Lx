# Shared SciPy build gates for the legacy workflows

This is a practical build checkpoint, not an additional recovered old workflow and not a new runtime. The current compact profile does not expose SciPy stats or ndimage. Original Statsmodels OLS, python-control, SALib Sobol and the scikit-image experiment share parts of the needed SciPy work; they should not each download and rebuild a full toolchain.

## Reusable functionality actually executed

One local metered WASI guest used the identified v71-native command module (SHA starts `03ad477d`) and loader (`2bf40602`) with the public compact stdlib ZIP (`b5f35e71`), **not** the active R2 ZIP. All six genuine `scipy.special` native kernels returned their analytical reference at the fixed inputs: `stdtr/stdtrit`, `fdtr/fdtri`, and `chdtr/chdtrc`. Max absolute error was 2.23e−16, exit 0, 318,869,220 of the existing 650 million local meter, one instance, zero Sites calls. Plot assets were empty placeholders because this was a non-plot diagnostic. This does not provide a `scipy.stats` package or a hosted result.

## One shared, demonstrated source-generation stage

The pinned SciPy 1.18.1 source and NumPy 2.5.4 declarations were verified against public Git blobs. One pinned pure Cython 3.3.0 wheel was used with upstream-compatible flags. Seven C/C++ outputs were generated with the expected initializer and, for extension modules, the shared Cython utility reference:

- `_cyutility.c`, `_stats.c`.
- `_sobol.c` with the upstream wasi-python temporary-file avoidance patch, `_ansari_swilk_statistics.c`, `_ni_label.c`.
- `_qmc_cy.cpp`, `_qmvnt_cy.cpp`.

The ndimage input inventory adds official pins for its main `_nd_image` C target and headers, not a built module. The SciPy Sobol table is a distinct 589,334-byte package resource identified by metadata, not the omitted old SALib table. The receipts record generated-text digests; generated paths can be embedded and the files themselves are not committed. Neither target-language compilation nor link was attempted in this checkpoint.

For a source-only reproduction, use the exact blobs and tool pin in the receipts. The base argument conventions are `-3 --fast-fail -Xfreethreading_compatible=True`. Make the shared Cython source once via `--generate-shared=OUTPUT`; each extension uses `--shared=scipy._cyutility --module-name DOTTED_NAME --include-dir BUILD_TREE --output-file OUTPUT INPUT`. The QMC C++ extensions additionally use `--cplus`. Match upstream NumPy and SciPy Cython-include layouts. For Sobol use the exact cited upstream two-hunk patch. Any source-only build-tree markers are not runtime libraries.

## Next dependency, not another large retry

The target still needs its ABI-matched WASI SDK 34 and CPython 3.15.2 build headers/configuration and relocatable archives, NumPy 2.5.4 generated C API and archives, SciPy's generated `scipy_config.h` and OpenBLAS/Qhull/Fortran ABI shims as appropriate. For full SciPy stats, an authentic `_stats` module, the real `interpolate.BSpline` pathway and ordinary optimization/static dependencies still matter. The `_stats_pythran` module may use upstream's pure Python alternative under the pinned Pythran-off build; this is not a reason to fake it. QMC also needs genuine spatial/sparse dependencies.

The [previous native build](../scipy-highs-milp/COLD-PUBLIC.md) spent 1,040.418 s and ~2.99 GB before its SciPy configure failure; the corrected `SOURCE_DATE_EPOCH`/`PYTHONHASHSEED` f2py probe was a version-only check, not a passed rebuild. Reuse a verified workbench or one shared corrected configuration stage before scheduling a native link. Keep all old access and budget limits, and verify the exact local candidate before any authorized hosted job.

`python3 -IB verify_saved.py` verifies these local receipts with no new execution. The V8 reactor memory comparison and formal L1 execution/recovery are separate.
