# CVXPY 1.6.5 with the SCIPY canonicalizer and OSQP

This experiments with CVXPY's own `Problem.solve` and the real
OSQP 1.0.4 `osqp.ext_builtin` binding. It does not use a substitute
modeler or solver. The scope is one fixed convex quadratic program
under the local LX WASI shim, not hosted Sites or all CVXPY problems.

## What changed

- Grounded in the [upstream release revision](https://github.com/cvxpy/cvxpy/tree/855923ca93d8d28342e2c6340bdbe3790981198f).
  The [source lock](cvxpy-source-lock.json) covers 347 files, including
  all runtime Python modules, the version template and the license.
- [The builder](build_cvxpy_bundle.py) derives a Python ZIP with
  346 matching CPython 3.15.2 bytecode modules and the license. SHA-256
  is pinned; all 1,988 entries from the original Sparse ZIP have the
  same uncompressed bytes. The output is 15,880,331 B.
- Only four imports move, all from module scope to the consumer:
  `convolve` and `fftconvolve` to their convolution paths,
  `entropy` to quantum relative entropy's numeric method, and DAQP's
  two `ctypes` aliases to its solver path. Their operations are **not**
  implemented by this build. The AST is otherwise unchanged for each
  affected file. No native CVXPY C++ extension was added; the fixture
  explicitly selects upstream `SCIPY_CANON_BACKEND`.
- The [same metered WASM and genuine OSQP bundle as before](METERED-OSQP.md)
  are used, without relinking. Zip inputs are read-only inside WASI.

## Independent pass gate

The [fixture](cvxpy_osqp_canon_qp.py) minimizes
`(x−4)²+(y−5)²`, with `x,y≥0` and `2x+y≤8`.
For a feasible point, the objective minus 5 is
`(x−2)²+(y−4)²+2(8−2x−y)≥0`. The unique optimum is (2,4), f=5,
with multiplier 2 for the budget inequality. Both the fixture and
the outer runner check the optimum, objective, inequality residual,
dual stationarity and complementarity to an absolute tolerance of
1e−6. The [prespecified gate](cvxpy-canon-intent.json) additionally
requires the actual solver, `optimal` status, and bounded execution.
The host tested the exact certificate and rejected six malformed or
wrong results; that is **not** a host CVXPY solve.

## Measured terminal

**PASS**, one [attempt](cvxpy-canon-attempt.json) and one
[terminal receipt](cvxpy-canon-result.json). The original two decision
variables were (2.0, 3.9999999999999996), objective 5.000000000000001,
and inequality multiplier 2.0000000000000004. CVXPY 1.6.5 used the
SCIPY canonicalizer and reported `optimal` after 75 OSQP 1.0.4 iterations.
Max error was 8.882e−16 in the floating checker and 1e−15
in a separate exact-rational check of the emitted decimal values.
No infeasibility was detected.

The guest used 449,478,544 of 650,000,000 LX ticks and exited 0.
Standard output was 237 B (SHA-256 `84a6c88f3bf08ed4f5a8ef9b2b59dff18a20aa7ae547ca3182ebda564993eae0`);
stderr was empty. Node 24.24.0 took 3.822 s including WASM compilation
and guest setup (outer process 4.218 s). Linear memory was capped at
96 MiB; this is not a peak RSS measurement. The loader's label
`site_worker` also appears in local runs and does not identify a hosted run.

The [bytecode build receipt](cvxpy-bundle-result.json) lists all four
pre/post import-deferral hashes. This success is separate from the
earlier [import-only diagnostics](README.md); the C++ canonicalizer,
other solvers, quantum entropy and convolution operations are not
established here. CVXPY's SCIPY **canonicalizer** is not the SciPy solver.

## Reproduction

Supply a clean CVXPY checkout at the locked revision, the original
Sparse Python ZIP, a matching CPython 3.15.2 bytecode compiler, and
the pinned [OSQP artifacts and LX shim](METERED-OSQP.md#reproduction-inputs).
Use separate names for the original ZIP and the isolated output.
The repository contains recipes and receipts, not vendored binaries.

```sh
python3.15 -I -B build_cvxpy_bundle.py CVXPY_CHECKOUT BASE_PYTHON_ZIP CVXPY_BUNDLE_DIR
node run_lx_cvxpy.mjs METERED_WASM CVXPY_BUNDLE_DIR/python315.zip OSQP_PROJECT_ZIP LOADER_DIR PLOT_DIR NEW_JOURNAL
```

Those commands stage and check only. For a separately authorized new
run, add `--run` to the Node command and cap it with
`timeout -k 3s 20s`. Preserve the process status and terminal receipt.
Do not automatically replay an unknown or interrupted attempt.
