# Weighted linear regression in offline LX

Use [dense numeric JSON](linear-dense.json) to fit one to four targets,
or [CSR numeric JSON](linear-csr.json) for a single target. This runs
scikit-learn 1.6.1 `LinearRegression` in the same offline LX WASI build as
the [classical estimators](CLASSICAL.md). It does not change a Site.

## Run with your own rows

After the [classical setup](CLASSICAL.md), copy either example to
`input.json`, replace the rows and run this preflight:

```sh
node run_classical.mjs linear "$LX_REPO" "$PAIR_A_DIR" link classical/project.zip classical/dependencies.zip my-linear-run input.json "$SKLEARN_SOURCE"
```

The input is data, not user-supplied code. The host verifies and packs
the original source and job in memory, admits the ZIPs, and by default
does not run a guest. To execute once, append `--run` with a fresh receipt
directory. Do not repeat an unresolved start. The JSON result in
`terminal.json` → `result.stdout` includes one coefficient vector and
intercept per target, query predictions (rows × targets), and weighted
training sum of squared errors. The dense path also reports rank and
singular values. Keep receipts private for sensitive inputs.

- Set `model` to `"linear"` and `format` to `"dense"` or `"csr"`.
  Both accept rectangular numeric rows. CSR converts these rows to a
  sparse matrix inside the guest; this is not sparse-file transport.
- Provide 2–128 `train` rows, 1–8 features, one `targets` row per training
  row and 1–32 `queries` of matching width. Even one target uses a list
  per row, such as `[[1], [2]]`. Optional `weights` have one value in
  [1e-8, 1e8] per training row. All numeric magnitudes are bounded by
  1e8 and the input file by 64 KiB. Inputs within these bounds may
  still exceed the unchanged execution limits or be ill-conditioned.
- This interface fits an intercept, uses `n_jobs=1` and does not expose
  the optional positive-coefficient or sparse multi-target paths.

## Observed, not inferred

Two separate clean terminal receipts used the same metered module with
650 million fuel per process and 96 MiB maximum WASM memory. Times include
module compilation. Both example jobs have eight training rows, two
features, unequal weights and five held-out queries.

| Solver path | Targets | Fuel | Time | Max absolute error | Start / result |
|---|---:|---:|---:|---:|---|
| Dense SciPy least squares | 2 | 540,050,316 | 4.571 s | 3.56e-15 or less | [start](linear-dense/started.json) / [terminal](linear-dense/terminal.json) |
| Sparse CSR LSQR | 1 | 540,073,484 | 5.429 s | 1.78e-15 or less | [start](linear-csr/started.json) / [terminal](linear-csr/terminal.json) |

The runner's `COMPLETED` status means the output agrees with its reported
coefficients and weighted errors. The [independent oracle](verify_linear.py)
separately solves these small full-rank cases by exact rational elimination.
It checked all intercepts, slopes, 15 held-out values and weighted errors
against an absolute tolerance of 1e-10. The exact training errors are
73868/6711 and 5442/2237; the first is shared by the sparse fit. This is
not an accuracy benchmark or a numerical guarantee for other datasets.

```sh
python3 -IB test_linear.py
python3 -IB verify_linear.py linear-dense linear-csr
```

To materialize a project without running it, call
`python3 -IB pack_linear.py "$SKLEARN_SOURCE" classical/project.zip classical/dependencies.zip input.json my-project.zip`.
The pinned [source packer](pack_linear.py) selects the original
`_preprocess_data`, `_rescale_data`, `LinearModel` and `LinearRegression`
definitions from the [1.6.1 source](https://github.com/scikit-learn/scikit-learn/blob/1.6.1/sklearn/linear_model/_base.py).
Their syntax trees matched upstream, including decorators. Unrelated
SGD-only dataset imports and other estimator families are excluded; no
regression algorithm is reimplemented or offloaded by the guest.
