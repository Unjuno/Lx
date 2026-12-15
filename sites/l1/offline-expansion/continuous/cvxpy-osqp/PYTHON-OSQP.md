# OSQP Python binding on WASI

This tests the [OSQP 1.0.4 Python wrapper](https://github.com/osqp/osqp-python/tree/a8b8eaefc3bb3bccaa992e2b2e456bd6cc8fcfaa)
and its actual pybind11 extension, not CVXPY or a hand-written substitute.
The [standalone C run](NATIVE-OSQP.md) is a **different** problem and result.

## Isolation and scope

* [The isolated link](python-link-result.json) compiled the pinned binding,
  appended `osqp.ext_builtin` to a private copy of the registration unit,
  and linked against the genuine OSQP/QDLDL archive. Each phase exited 0
  with empty stderr. The original link argument vector and 312 object or
  archive inputs are SHA-256 checked. No shared runtime was overwritten.
* The resulting 33,790,258-byte WASM has SHA-256
  `3b67bed2dbfa25047698a8caaaf8e72cf67a3375c5f0c0b271e3d75a852d47ec`,
  42 WASI preview 1 imports and 640–1536 64-KiB memory pages. It is
  235,826 bytes above the historical 32-MiB **pre-metering** target.
  It is neither a metered LX build nor eligible for deployment as-is.
* The 255,380-byte project ZIP includes unchanged OSQP package entry
  points and solver interface, a generated version field, Jinja2 3.1.6,
  MarkupSafe 3.0.4, and license texts. Four large Jinja modules use
  unmodified source instead of bytecode, verified against SHA-256 and
  PEP 552 source hashes. No wrapper math is modified. Code generation
  and optional solver backends are not included in the test.
* The offline probe uses Wasmtime 51 with 650,000,000 **instruction**
  fuel units, 96 MiB of guest linear memory, a 20-second wall clock cap,
  no network, and only private read-only ZIP inputs. This budget is not
  numerically comparable to the function/loop ticks in LX.

## Rebuild

The Git checkout alone is insufficient. Supply the OSQP Python checkout
above, the prior C build directory, the pinned LX Sparse cross-link
workspace with WASI SDK 34, the donor artifacts directory, matching
Jinja 3.1.6 source, Wasmtime and the recorded `1f9ebd36…` stdlib ZIP.
The supplied Python code is prefixed with
`b'import sys\nsys.path.insert(0, "/work/project.zip")\n'`.

```sh
python link_python.py OSQP_PYTHON OSQP_BUILD LX_BUILD OUT --link
python stage_python.py OSQP_PYTHON DONOR JINJA_SOURCE project.zip
python run_python.py OUT/python-osqp.wasm WASMTIME python315.zip project.zip ATTEMPT
python run_python.py OUT/python-osqp.wasm WASMTIME python315.zip project.zip ATTEMPT --run
```

The last command is a new, explicitly authorized run only. Never reuse a
previous attempt directory, and do not replay an unresolved launch.

## Independent optimum

Minimize `f=(x+2)²+2(y−2)²+3(z−3)²`, with `x+y+z=4` and all three
coordinates in [0,10]. The quadratic solver uses `P=diag(2,4,6)`,
`q=(4,−8,−18)`; add 39 to recover f. For every feasible point,

```text
f − 26/5 = x² + 2(y−7/5)² + 3(z−13/5)² + (32/5)x ≥ 0.
```

Hence the unique optimum is (0,7/5,13/5), with equality/box dual vector
(12/5,−32/5,0,0). The checker requires absolute tolerance 1e−6 for
feasibility, solution, objective, stationarity, dual and complementarity.

## Observed gate

[One translation attempt](python-result.json) failed **before Python
startup**. Wasmtime 51 rejected WASM function 5314, byte offset 2,795,810:
`legacy_exceptions feature required for try instruction`, even with
`-W exceptions=y`. Exit 1, stdout 0 B, stderr 212 B, wall time 6.659 s.
No Python solve, objective or import result can be inferred. Separately,
Node 24.24.0/V8 13.6 returned true from `WebAssembly.validate` on the
same binary; that is static validation, not instantiation or execution.
