# Historical xarray 2026.9.0 labeled groupby on archived LX WASI

Run the actual `xarray.DataArray.groupby("cohort").sum(dim="sample")`
API from the `2026.9.0` release pinned in the [old Linux science
lock](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/science-extra-lock.json).
The synthetic input has unsequential sample IDs, interleaved cohort labels,
and the feature order `gain,cost`. The archive's xarray is the same
version's compiled module, not the Linux lock's wheel bytes. The
execution stack uses pandas 3.1.0, NumPy 2.5.4, and packaging 26.3;
the Linux stack had pandas 2.2.3, NumPy 2.2.6, and packaging 26.4.

The independent stdlib oracle and real guest agreed on:

| Cohort | gain | cost |
| --- | ---: | ---: |
| alpha | 18 | 6 |
| beta | 15 | 18 |

The result has dimensions `(cohort, feature)` and retains the feature
order, the array name `reading` and units `score`. Selecting by labels in
`beta,alpha` × `cost,gain` order returns `[[18,15],[6,18]]`.
The scalar `beta/cost` is 18. The six original sample identifiers remain
in their input order. No Dask, flox, bottleneck or numbagg backend is used.

The successful metered guest consumed 411,160,293 of 650,000,000 fuel,
emitted 316 verified bytes, exited 0, and had no stderr. See
`xarray-wasi-acceptance.json`. The simpler shim rejected the mismatched
binary before launching any guest; the correct archived Site shim
denies `fd_renumber` explicitly. On the paired shim, missing archived
`_sysconfigdata__wasi_wasm32-wasi` and then Pandas' unconditional
`import mmap` were the first import blockers. The successful projection
adds the exact sysconfig module and the donor's pre-existing import-only
`mmap.pyc`. Its implementation raises on actual mapping; no memory
mapping, file format IO, or native Linux ABI is supported by this proof.

## Offline replay

Use the same existing WASI archive root as the other fixtures, plus its
archived `kmeans-v56/` saved binary, original Site shim, runtime descriptor,
and `upstream-src/downloads/matplotlib-3.11.2.tar.gz` source. In a fresh
writable directory, run:

```sh
python3 -B test_labeled_oracle.py
python3 -B recover_xarray_plot_assets.py "$ARCHIVE" paired-plot-assets.bin
python3 -B prepare_xarray_stdlib.py "$ARCHIVE" test-xarray-complete-stdlib.zip > projection.actual.json
cmp projection.json projection.actual.json
node verify_xarray_wasi.mjs "$ARCHIVE" . --verify-only
node verify_xarray_wasi.mjs "$ARCHIVE" .
```

The fixed plot assets are a requirement of the paired runner, not of the
groupby operation. The recovery tool verifies the exact archive asset
digest, and the projection leaves all 1,733 base members unchanged.
This is local verification only: the projection is not an installable
wheel bundle, v71 has not been changed or tested here, and no support is
claimed for the complete xarray API or larger workloads.
