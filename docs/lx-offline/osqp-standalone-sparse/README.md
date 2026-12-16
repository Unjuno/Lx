# Standalone OSQP for the archived sparse QP (source stage)

This carries over the **exact matrices** from the [verified Python OSQP sparse-QP test](https://github.com/Unjuno/Lx/blob/bd0eb763df25d87aeadbd935d27b34064681d9a3/sites/l1/offline-expansion/continuous/cvxpy-osqp/PYTHON-OSQP.md), but calls the standalone upstream C solver and QDLDL. It is a new provider artifact, not a replacement for Python OSQP, HiGHS or any hosted profile. The older OSQP 1.0.4 is the **Python wrapper** version; this candidate uses the pinned genuine OSQP C core 1.0.0. Neither a new native link nor a guest has been launched.

## Public source and smallest justified footprint

The [manifest](source-manifest.json) covers 70 exact files drawn from [OSQP commit 236713ce](https://github.com/osqp/osqp/tree/236713ce9a56c182ac3230d52108f952afce1523) and [QDLDL commit 138fdac5](https://github.com/osqp/qdldl/tree/138fdac58b9cd1c4137ff1b99152c8108a6cff5b), including the vendored AMD source and notices. All 70 were fetched again by immutable commit and matched the published aggregate `1439287c8396c3ca3dc34f7d0bc39516aef4f59b4a569ce434955ffd7ebb9fc6`. The two upstream licenses are Apache-2.0 and the bundled AMD notice is BSD-3-Clause. This PR contains original project sources and pinned identities, not third-party binaries.

The [previous standalone projection](https://github.com/Unjuno/Lx/blob/bd0eb763df25d87aeadbd935d27b34064681d9a3/sites/l1/offline-expansion/continuous/cvxpy-osqp/NATIVE-OSQP.md) is a different fixed problem. Its measured module was **74,050 bytes** with two initial pages and eight Preview 1 imports. The prior Python sparse-QP artifact, by contrast, was 32,847,111 bytes before its Python ZIP. Prefer the single fixed C command here: no CPython, PyBind, NumPy/SciPy, CVXPY, ZIP, hosted filesystem or external algebra backend. Core still runs actual OSQP+AMD/QDLDL, double precision with 32-bit sparse indices. Mode-1 embedded code generation could shrink it further, but it needs a separately verified generated workspace; it is not necessary to reproduce this workload and is not part of these pins.

For a later allocated build, use the immutable [serial 28-TU builder](https://github.com/Unjuno/Lx/blob/bd0eb763df25d87aeadbd935d27b34064681d9a3/sites/l1/offline-expansion/continuous/cvxpy-osqp/build_solver.py) for source/configuration/toolchain and archive flags. Build or authenticate **only** its exact 131,402-byte solver archive `d872c46f12992ff77f15f2eff478647526a217e28b5b0b938b07aef3ac697c3c`; do not relink or run the historical projection as part of the new workload. The new executable links [`solve_sparse_qp.c`](solve_sparse_qp.c) (SHA-256 `84ad9982199b6b31b96cff62df9a18cba8bd70366f6e069f784af25f33cad1e8`) with the same include/config and direct static WASI SDK 34 link, adding no runtime beyond WASI libc/libm. Gate it on actual Wasm validation, pinned solver symbols, no start section and no unknown imports. The allowed set is **at most** the historical eight Preview 1 functions: `clock_time_get`, `fd_close`, `fd_fdstat_get`, `fd_prestat_get`, `fd_prestat_dir_name`, `fd_seek`, `fd_write`, `proc_exit`. No preopened directories or inherited environment. Reject new path/environment/network/random capabilities; do not allow unresolved symbols.

Planning cap: **128 KiB maximum module**, no more than **8 initial 64-KiB pages**, one private wasm32 memory capped at **96 MiB**. These are limits for the new candidate, not measurements, and no claims are made about the true minimum. For a later separate guest, prefer the historically pinned Wasmtime 51 (local tool raw SHA matched the public receipt) with 650M instruction fuel, 20 seconds, stdout ≤2,000 bytes and bounded stderr, no threads or network. Wasmtime instruction fuel is not LX entry/loop fuel; do not compare them. Require fresh start and terminal receipts. No replay on an unresolved run.

## Independent exact certificate

The original matrix data is `P=diag(2,4,6)`, `q=(4,-8,-18)`, `A=[ones; I]`, lower `(4,0,0,0)`, upper `(4,10,10,10)`, and add constant 39 to the solver objective. Equivalently, minimize `f=(x+2)^2+2(y-2)^2+3(z-3)^2` over `x+y+z=4`, `0≤x,y,z≤10`.

For all feasible points,

```text
f - 26/5 = x² + 2(y−7/5)² + 3(z−13/5)² + (32/5)x ≥ 0.
```

Equality requires the unique `(0,7/5,13/5)`. The signed dual vector is `(12/5,-32/5,0,0)` (negative for the active lower box bound). The checker uses exact rational arithmetic on the returned decimal values and tests all bounds, stationarity, signed lower/upper complementarity, recomputed objective, and the exact bound/solution within absolute `1e-6`. It does not call OSQP or another numerical solver.

```sh
python3 -BI verify_sparse_qp.py captured-stdout.jsonl
```

**Host-only validation:** the measured older Python vector was checked in an explicitly synthetic C-envelope to exercise the oracle (maximum residual about `1.11e-12`). Nine altered records were refused (wrong producer/status, dual sign, primal, objective, Boolean/nonfinite, iteration limit and extra stdout). None of these was a new C solve. The standalone C source is still uncompiled.
