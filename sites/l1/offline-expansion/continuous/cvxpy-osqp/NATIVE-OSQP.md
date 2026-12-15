# Standalone OSQP on WASI

This is an **offline C API milestone**, not a Python package, a CVXPY solve,
a general-purpose guest interface or a Sites deployment. The guest has a
single fixed input. The solver and sparse factorization are upstream C, not
a closed-form replacement.

## Inputs and reproduction

Use unmodified checkouts in `SOURCE/osqp` at
[OSQP 1.0.0](https://github.com/osqp/osqp/tree/236713ce9a56c182ac3230d52108f952afce1523)
and `SOURCE/qdldl` at
[QDLDL 0.1.8](https://github.com/osqp/qdldl/tree/138fdac58b9cd1c4137ff1b99152c8108a6cff5b).
Their licenses are Apache-2.0; the vendored AMD directory carries its own
BSD-3-Clause notice. No third-party tree, compiled archive or binary is
distributed here. Use the pinned x86-64 Linux WASI SDK 34 and Wasmtime 51
**as build and test tools**, Python 3.10+ and Node for static inspection.
The resulting guest imports WASI preview 1 only.

```sh
python build_solver.py SOURCE WASI_SDK BUILD --build
python run_solver.py BUILD WASMTIME
python run_solver.py BUILD WASMTIME --run
```

Use a new build directory. The first script pins 70 inputs by sorted
`path || NUL || SHA256(file)` aggregate and models the upstream configuration:
built-in algebra, double precision, 32-bit indices, AMD and QDLDL. It
compiles 28 translation units serially, checks library symbols and links
the fixed fixture. The build may emit duplicate NTIMER/NPRINT macro
warnings from SuiteSparse headers. The runner pins the archive, module
and Wasmtime, verifies imports, exports and memory limits without
instantiating the module, then optionally executes it once with no
preopened directories or network. An existing `solver.called` blocks a
second launch; a missing result after launch is not permission to retry.

## Independent check

Minimize `f = (x−4)² + (y−5)²` over `x,y ≥ 0, 2x+y ≤ 8`. OSQP uses a
diagonal Hessian of 2 and linear term (−8,−10); add 41 to recover f.
The identity `f−5 = (x−2)²+(y−4)² + 2(8−2x−y)` proves the unique
minimizer (2,4). The constraint dual is (0,0,2). The checker requires
solved status plus absolute error ≤ 1e−6 for the primal coordinates,
feasibility, both objective checks, dual, stationarity and complementarity.

[Linked module](build-result.json): 74,050 B, SHA-256
`36ab743b1ca0c1a23c3b13dc560d89624adabb3a829e1cb48adb20fba59838f6`.
[One guest execution](solver-result.json): exit 0, no stderr, 50 iterations,
x = 1.9999999999999993, y = 4.0000000000000009, f = 5.0000000000000071.
Primal violation was 0 and the largest absolute certificate error was
7.11e−15. Wall time was 0.07068 s including startup on this host; it is
not a benchmark. 650 million fuel and 96 MiB are upper bounds, not measured
resource use. This does not remove the [Python import blockers](README.md).
