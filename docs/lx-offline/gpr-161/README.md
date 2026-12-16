# Fixed RBF Gaussian-process posterior in LX

**One verified fit in offline LX WASI.** This profile extends
scikit-learn 1.6.1 to regression with uncertainty, not another
point-estimate-only model.

| Result | Measured |
|---|---:|
| Posterior means and standard deviations | 5 each; max errors 4.72e−16 and 1.67e−16 |
| Posterior covariance | 25 entries; max error 1.12e−16 |
| Log marginal likelihood | −7.59218650793124; error 1.78e−15 |
| Fuel | 541,519,602 / 650,000,000 |
| Runner-call elapsed time | 3,502 ms |
| Result | 767 bytes; exit 0 and empty stderr |

The runner time excludes compilation of the WASM module. The
[actual start](wasi-receipt/started.json) and [terminal](wasi-receipt/terminal.json)
come from one fit with no replay. To recheck the saved values without
running a guest:

```sh
python3 -IB -c 'import json,sys;sys.stdout.write(json.load(open("wasi-receipt/terminal.json"))["result"]["stdout"])' | python3 -IB gpr_check.py
```

| Candidate | Decision |
|---|---|
| Fixed RBF Gaussian process | Chosen: posterior mean, uncertainty and likelihood; reuses existing SciPy LAPACK |
| PCA | Useful lower-cost compression, but LX already has an end-to-end dimensionality reduction workflow |
| SVM | Deferred: dense and sparse libsvm/liblinear compiled dependencies broaden the link scope |

The pinned upstream `GaussianProcessRegressor` performs fit,
prediction, posterior covariance and marginal likelihood. Its
upstream RBF class retains the same kernel evaluation body.
The compact runtime contains genuine SciPy Cholesky and
triangular solve but not scipy.spatial.distance. A private adapter
does only finite float64 squared Euclidean distances and condensed
matrix conversion. It does not install any SciPy stand-in. The
43 MiB historical distance variant does not meet the current 32 MiB
module cap unchanged. No optimization, normalization, other kernels
or full scikit-learn wheel is claimed.

The fixed data use three training observations and five queries,
including a repeat and an extrapolation. Noise variances differ
by observation. Because the input coordinates are integers and the
pinned variation scale gives correlation `2^(-(x-y)^2)`, the independent
[oracle](gpr_oracle.py) can invert the exact rational training matrix
and compute its determinant, 1515/1024, without sklearn or SciPy.
The [host fit](host-control.json) verified every mean, standard
deviation, 25 covariance values and the log marginal likelihood
with worst absolute discrepancy below 1.8e−15. Adapter validation
compared 323 distances to the host SciPy spatial module.

The [admission](admission.json) verifies the 179,609-byte project
and unchanged module with 42 WASI imports, max 96 MiB linear memory
and cap 650,000,000 fuel, without instantiating the guest. It is not
evidence of the candidate’s actual fuel, runtime or output.

Pass the original classical archives and sklearn 1.6.1 checkout to
`pack_gpr.py`. Use the strict project entry module `lx_model`.
For local validation see the arguments in `run_gpr.mjs` and the
[pinned module build](../umap-057/NATIVE.md). The launcher defaults
to project-only checks; `--admit` uses `LX_GPR_PROJECT_SHA` from
the dry result. Any separately approved `--run` needs the admission
in `LX_GPR_ADMISSION` and a fresh receipt directory. Never repeat
an unresolved start. No Sites action is involved.
