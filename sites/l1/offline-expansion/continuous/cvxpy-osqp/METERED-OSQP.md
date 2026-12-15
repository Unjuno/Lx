# Python OSQP: bounded solve on the metered LX runtime

**Passed offline.** The public Python API of OSQP 1.0.4 solved one sparse
quadratic program inside WASI. It used the upstream Python interface,
the built-in pybind11 extension and the real OSQP/QDLDL library.
This is **not** a CVXPY result, a full-package compatibility test or
a deployment to Sites. The loader labels its result `site_worker`
even when called locally; here the host was Node 24.24.0.

## What ran

The [fixture](osqp_python_qp.py) calls `osqp.OSQP(algebra="builtin")`,
`setup` and `solve(raise_error=True)`, checks the solved status and
enforces the [analytic certificate](PYTHON-OSQP.md#independent-optimum).
The [runner](run_lx_osqp.mjs) checks the certificate again outside WASI.

| Quantity | [One observed run](lx-result.json) |
| --- | ---: |
| Solution, rounded | (0, 1.4, 2.6) |
| Objective, including the constant 39 | 5.199999999999889 (exact 26/5) |
| Iterations | 75 |
| Maximum feasibility error | 2.85e−14 or less |
| Largest checked error, including stationarity | 1.12e−12 or less (limit 1e−6) |
| LX function and loop ticks | 343,425,956 / 650,000,000 |
| Elapsed, including WASM compilation and setup | 2,928.66 ms |
| Exit / stdout / stderr | 0 / 254 B / 0 B |

The wall clock is a single local observation, not a latency estimate for
Sites. The measured input was the same prefixed source and 255,380-byte
project ZIP as the [earlier Wasmtime probe](PYTHON-OSQP.md#observed-gate).
That probe failed during translation, before Python ran. The compact
module and V8 execution engine here are different; the two fuel units
cannot be compared.

## Why it fits

The [compact relink](meter-result.json) retains the solver, binding and
existing LX Sparse link inputs. Compressing relocations reduced the raw
module from 33,790,258 to 32,407,090 bytes. The metered module is
**32,847,111 bytes**, 707,321 below the 32 MiB target. It retains the
42 WASI Preview 1 imports and 40–96 MiB guest linear memory bounds.
These bounds do not measure total host memory or guarantee Site capacity.

The [meter](meter_python.py) adds a debit at each of 36,694 function
entries and 73,247 loop headers. A separate [byte-level check](verify_meter.py)
removed 109,941 calls from the pinned pair and recovered every original
function body exactly. It also checks that the type, import, table,
memory, element, data and tag sections are unchanged.

## Reproduction inputs

First use the [binding and project builders](PYTHON-OSQP.md#rebuild);
only the link and stage commands are needed. Supply the same pinned
cross-build inputs, WABT tools, Python ZIP, original LX loader with
its shim, and plot assets (`fonts.raw`, `runtime-archive.json`).
The checkout alone is insufficient. The runner checks source, ZIP,
WASM, shim and asset identities before creating a journal.

```sh
python meter_python.py LX_BUILD OSQP_BUILD OUT WABT_BIN FRESH_METER_DIR --build
python verify_meter.py FRESH_METER_DIR
node run_lx_osqp.mjs FRESH_METER_DIR/metered.wasm python315.zip project.zip LOADER_DIR PLOT_DIR NEW_JOURNAL
```

The last command only checks the inputs. For a separately authorized
new launch, use a fresh journal and run exactly once:

```sh
timeout -k 3s 20s node run_lx_osqp.mjs FRESH_METER_DIR/metered.wasm python315.zip project.zip LOADER_DIR PLOT_DIR NEW_JOURNAL --run
```

Keep both the process exit status and `lx-result.json`. An attempt
without a terminal receipt is unresolved; do not automatically replay it.
