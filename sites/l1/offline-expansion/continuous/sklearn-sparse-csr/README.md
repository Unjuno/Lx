# Official scikit-learn sparse row-norm kernel

One scoped archived offline WASI call ran genuine `sparsefuncs_fast.csr_row_norms` from scikit-learn 1.6.1 on actual SciPy CSR arrays. For three value dtypes and two index widths all 24 squared norms were exact, with each group equal to `[25,0,4,14]` and stdout identical to the independent oracle. Observed clean exit, 308,644,943/350M fuel, 2.345 s including compilation. [Terminal](sparse-guest-1/terminal.json), [reference](sparse-reference.json), [link evidence](sparse-link-1/link-result.json). Upstream sources include COPYING.

Top-level scikit-learn was deliberately not imported. No `BaseEstimator`, full distribution, production Sites, or new distribution coverage claim; no binaries are distributed.
