# Historical SciPy sparse assembly and solve on archived LX WASI

Real `scipy.sparse.coo_matrix`, `tocsr`, canonicalization and
`scipy.sparse.linalg.spsolve(use_umfpack=False)` ran in the archived
SciPy **1.18.1** / NumPy **2.5.4** / CPython **3.15.2** WASI guest.
This checks the same sparse assembly/solve operations used by the
[old engineering workload](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L164-L192),
not the full historical FEM workflow or its pinned SciPy 1.15.3
Linux wheel. The separate host check used SciPy **1.17.0** / NumPy **2.3.5**.

## Fixed inputs and exact structural results

The representative 4×4 matrix is

```text
 5 -2  0 -1
-2  6 -1  0
 0 -1  7 -2
-1  0 -2  6
```

Its input contains 15 unsorted COO rows, including a repeated diagonal
and a pair of cancelling off-diagonal terms. COO→CSR merges duplicates
to 13 coordinates; removing the stored zero leaves exactly 12.
The actual CSR has Int32 `indptr = [0,3,6,9,12]` and
`indices = [0,1,3,0,1,2,1,2,3,0,2,3]`. Float64
`data = [5,-2,-1,-2,6,-1,-1,7,-2,-1,-2,6]`.

For RHS `[-2,11,-15,19]`, the solution rounded to 12 places is
`[1,2,-1,3]`. The guest infinity-norm residual is
`3.552713678800501e-15` (limit `1e-12`). Separately, the saved
2×2 sparse runtime smoke, matrix `[[2,-1],[-1,2]]` and RHS
`[1,1]`, returns `[1,1]` with zero residual. The independent
stdlib oracle derives the CSR arrays and verifies RHS using integers.

## Offline replay

Use the earlier archived lightweight shim together with the pinned
`l1-scipy-special-sizeopt-abi.metered.wasm` and
`research-integrated-scipy.zip.gz` files in `ARCHIVE`:

```sh
python3 -B test_sparse_csr_solve.py   # host SciPy installed
node verify_sparse_wasi.mjs "$ARCHIVE" . --verify-only
node verify_sparse_wasi.mjs "$ARCHIVE" .
```

The verifier hashes all files before launching and checks full CSR
structure, compressed storage types, numerical results, and the
residual threshold. One archived guest used 354,523,209 fuel and
returned 648 verified stdout bytes, exit zero and no stderr.
This covers the demonstrated SuperLU path only. UMFPACK, other sparse
backends, FEM runtime parity, huge matrices, and hosted v71 were not
tested. Fixture validation bounds of 32×32 and 256 COO terms are not
hosted or SciPy library limits.
